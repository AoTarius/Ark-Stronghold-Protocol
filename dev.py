"""Start the three local development servers on macOS/Linux."""

import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERVICES = {
    "后端": ["uv", "run", "--directory", "backend", "uvicorn", "app.main:app", "--reload"],
    "玩家端": ["npm", "run", "dev"],
    "管理端": ["npm", "run", "dev:admin"],
}


def stop_requested(signum, frame):
    raise KeyboardInterrupt


def shutdown(processes):
    # npm 和 uvicorn --reload 都可能创建子进程，按独立进程组关闭。
    for sig in (signal.SIGTERM, signal.SIGKILL):
        for proc in processes:
            try:
                os.killpg(proc.pid, sig)
            except ProcessLookupError:
                pass
        deadline = time.monotonic() + 4
        for proc in processes:
            try:
                proc.wait(timeout=max(0, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                pass
        if sig == signal.SIGTERM:
            time.sleep(0.3)


def main():
    signal.signal(signal.SIGTERM, stop_requested)
    processes = {}
    try:
        for name, command in SERVICES.items():
            processes[name] = subprocess.Popen(command, cwd=ROOT, start_new_session=True)
        print("\n玩家端  http://localhost:5173/\n管理端  http://localhost:5174/admin/"
              "\nAPI     http://127.0.0.1:8000/docs\n按 Ctrl+C 停止全部开发服务。\n", flush=True)
        while True:
            for name, proc in processes.items():
                if proc.poll() is not None:
                    print(f"{name}已退出，请检查上方日志和端口占用。", file=sys.stderr)
                    return 1
            time.sleep(0.25)
    except KeyboardInterrupt:
        return 0
    except OSError as exc:
        print(f"无法启动开发服务：{exc}", file=sys.stderr)
        return 1
    finally:
        signal.signal(signal.SIGINT, signal.SIG_IGN)
        signal.signal(signal.SIGTERM, signal.SIG_IGN)
        shutdown(processes.values())


if __name__ == "__main__":
    sys.exit(main())
