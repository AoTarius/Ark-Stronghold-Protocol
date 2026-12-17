from pathlib import Path
from tempfile import NamedTemporaryFile
from time import sleep
from urllib.parse import urlsplit

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


def save(path: Path, data: bytes) -> None:
    """同目录原子替换，避免留下半个文件。"""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as output:
        temporary = Path(output.name)
        try:
            output.write(data)
            output.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)


def session() -> requests.Session:
    client = requests.Session()
    client.headers["User-Agent"] = "Ark-Stronghold-Protocol/0.1 (PRTS data import)"
    retry = Retry(total=3, backoff_factor=1, status_forcelist=(429, 500, 502, 503, 504))
    client.mount("https://", HTTPAdapter(max_retries=retry))
    return client


def fetch(client: requests.Session, url: str, *, image: bool = False) -> bytes:
    parts = urlsplit(url)
    host = "media.prts.wiki" if image else "prts.wiki"
    if parts.scheme != "https" or parts.netloc != host:
        raise ValueError(f"非预期的来源：{url}")
    sleep(0.6)
    with client.get(url, timeout=(8, 30), allow_redirects=False) as response:
        response.raise_for_status()
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}：{url}")
        data = response.content
        if image:
            if not data.startswith(b"\x89PNG\r\n\x1a\n") or not data.endswith(b"IEND\xaeB`\x82"):
                raise ValueError(f"未收到完整的 PNG 文件：{url}")
        elif b"mw-content-text" not in data:
            raise ValueError(f"未收到 PRTS 正文：{url}")
        return data
