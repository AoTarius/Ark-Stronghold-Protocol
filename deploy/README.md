# 第一次维护卫戍协议网站

**在 Mac 上打开 VS Code，打开项目根目录，选择「终端 → 新建终端」。** 下面的命令都在这个窗口执行。你可以继续用腾讯云网页查看服务器文件，日常发布不用再手动上传压缩包。

先输入 `ls`。如果能同时看到 `package.json`、`deploy`、`frontend` 和 `backend`，就找对地方了。一次执行一条命令，遇到报错先停下来。

## 先试三条只读命令

### 1. 网站现在跑的是哪一版？

```sh
npm run server:status
```

首次上线时的输出大致如下，第一行的长串字符是 Git 提交编号。

```text
当前版本 v1.0.0 4634104a849fe53f28aa300dfaf564cacb41effe
active
enabled
数据库结构 v7
```

- `active` 表示程序正在运行。
- `enabled` 表示服务器重启后会自动启动程序。
- `v1.0.0` 是网站程序版本，`v7` 是数据库表结构版本，两者各自编号。

### 2. 服务器保留了哪些版本？

```sh
npm run server:versions
```

星号 `*` 标出当前版本。只有一行 `* v1.0.0` 时，服务器上还没有第二个版本可供切换。

### 3. 网站能正常用吗？

```sh
npm run server:check
```

看到「验证通过」表示程序与当前版本一致，Nginx 的 HTTP 跳转、HTTPS 证书、玩家端页面、推荐接口和访问限制通过了服务器本机检查。脚本用站点的公网 IP 或域名校验证书，通过回环地址连接 Nginx。云防火墙和公网连通性还需从外网验证。

在电脑上用旧的 HTTP 分享链接打开玩法，确认浏览器自动转到同一条 HTTPS 地址。用新版桌面 Chrome 或 Edge 点击「悬浮窗」，再关闭小窗确认主页面恢复。

**第一次使用，做到这里就可以了。** 以下按你要做的事情选择操作。

## 我只是想改一条攻略

```sh
npm run server:admin
```

保持终端打开，在这台 Mac 上访问 [管理端](http://127.0.0.1:18000/admin/)。该命令通过 SSH 把本机的 18000 端口连接到服务器内部的 8000 端口。**这里修改的是线上数据。** 编辑玩法无需重新发布程序。基础资料按管理端的「版本发布」流程生效。

用完按 `Ctrl + C` 关闭连接，玩家仍能访问网站。

## 我采集了新头像或图标，怎样补到线上？

在 Mac 的项目根目录运行以下命令。工具直接读取本地 `assets/`，通过 SSH 别名 `lighthouse` 将缺少的图片补到服务器的 `/opt/ark-stronghold/shared/assets/`。无需提交图片、打标签、发布程序或重启网站。

### 1. 预览会上传哪些图片

```sh
npm run server:assets -- --dry-run
```

这一步会连接服务器比对路径，但不会写入。假设你刚采集了一张新头像，可能看到如下输出。

```text
>f+++++++ operators/新干员.png
待补传 1 张图片。已有文件保持不变。
```

如果显示「待补传 0 张图片」，就可以停在这里。同一个相对路径已存在时会跳过，即使本地图片改过也不会覆盖。需要替换旧图时，可给新图换一个文件名，上传后再更新对应的图标路径。

### 2. 确认列表后补传

```sh
npm run server:assets
```

例如 `assets/operators/新干员.png` 会上传到 `/opt/ark-stronghold/shared/assets/operators/新干员.png`。所有线上版本共享这份素材，切换程序版本不会撤销此次上传。

### 3. 检查结果

再次执行 `npm run server:assets -- --dry-run`，通常应显示「待补传 0 张图片」。如果网络中断，可以重新预览再补传。已配置好图标路径的干员可以直接在图鉴里检查头像。

- **只补图，不改数据库。** 新头像不会自动创建干员记录。还需要在管理端维护对应资料，按需发布基础数据。
- 仅处理 `assets/` 下 `operators`、`assist_operators`、`covenants`、`equipment`、`strategies`、`traits` 六个目录内的直接子文件，扩展名为 `.png`。跳过隐藏文件和软链接。发现空图片时会停止，请先重新采集。
- 本地删图不会删除线上文件。上传的图片能通过网站公开访问，请先核对预览列表。
- Mac 和服务器都需要安装 `rsync`。连接失败时先用 `ssh lighthouse` 检查登录，登录后输入 `exit` 返回 Mac。

## 我在 Mac 上维护好了数据，怎样全量同步到线上？

方向是 **Mac 的 `data/database/stronghold.db` → 服务器的 `/opt/ark-stronghold/shared/data/database/stronghold.db`**。所有线上程序版本共用这份数据库。只更新攻略和资料时，无需打标签、发布程序或手动复制文件。

### 1. 先看差异，不改线上

在 Mac 本地管理端保存玩法，需要发布的基础资料先完成「版本发布」。检查本地玩家页面后，回到项目根目录运行：

```sh
npm run server:database -- --dry-run
```

脚本通过 SQLite 生成临时快照，通过 SSH 只读查询服务器。不会上传数据库、停服或写入线上数据。两端都检查完整性、外键、结构版本和表结构。结束后本地临时快照自动清除。

输出中的数字按「本地 / 线上」排列。例如 `玩法  145 / 139` 表示替换后线上将使用本地全部 145 条玩法。**不会合并记录。** 即使数量相同，攻略内容也可能不同。请先确认线上没有需要保留的独有修改，并确认你知道本地管理员的登录密码。

### 2. 确认要覆盖，再执行

如果有新图片，先运行 `npm run server:assets` 补传。选访问较少的时间，暂停两边的编辑，保持网络连接并执行：

```sh
npm run server:database
```

命令会重新生成快照并显示最新对比。核对目标主机和数量后，输入大写 `REPLACE` 再按回车才会上传。直接回车即可取消。

**正式同步会短暂停服，覆盖玩法、基础资料、管理员账号及密码、草稿和历史记录。** 程序和图片保持不变。服务器会检查上传是否完整，停服后备份并校验旧库，再写入快照、启动服务并检查页面和接口。若写入或启动验证失败，脚本会尝试恢复原库并重新启动。备份保存在 `shared/data/backups/before-database-*.db`。

### 3. 检查是否成功

看到「共享数据库已全量替换并验证」后，运行 `npm run server:check`，再在公网玩家端打开刚修改的攻略。需要进入线上管理端时，用本地库中的账号重新登录。

如果提示表结构不同、外键错误或本地缺少可用管理员，先修复再预览。若同步时连接中断，先检查 `npm run server:status`、`npm run server:check` 和部署日志，确认数据状态再操作。**程序回滚不会恢复数据库**，误覆盖时保留替换前的备份，不要反复同步。

## 我想先备份数据库

```sh
npm run server:backup
```

成功后会打印服务器上的备份路径。脚本使用 SQLite 备份功能，并检查副本是否完整。发布和回滚前也会自动执行一次。

备份在同一台服务器的 `/opt/ark-stronghold/shared/data/backups/`。为防服务器丢失，可以用腾讯云文件管理器下载一份到 Mac 的私人目录。备份可能含管理员信息，请勿公开或提交到 Git。图片要另存一份。脚本不会定时备份或自动清理旧文件。

## 我改了网站代码，想发布新版

**先提交（commit），再演练，通过后打标签（tag），最后发布。**

`git commit` 把已暂存的改动保存为一次提交。`git tag` 默认给当前提交（`HEAD`）取一个固定的名字，例如 `v1.0.1`。一个版本可以包含多次提交，只需给准备上线的最后一次提交打标签。

如果先打标签再提交，标签仍指向上一次提交，新改动不会包含在该版本中。本项目的发布脚本发现标签与 `HEAD` 不一致时会停止发布。

下面用修复一个页面问题、发布 `v1.0.1` 举例。请换成你实际要发布的版本号。**正式发布会短暂重启网站，管理员需重新登录。** 选一个访问较少的时间，发布中保持网络和终端开启。

### 1. 保存代码并记录变更

日常开发无需逐次更新日志。准备正式发布时，先在本地试用并提交改好的功能，再编辑 [更新日志](../CHANGELOG.md)，写下版本号、日期和玩家能看到的变化。**第 3 步的标签就打在这次提交更新日志的 commit 上。**

```sh
git status
git diff
```

确认修改范围后，暂存更新日志并检查暂存内容，确认没有数据库、压缩包或私钥，再提交。

```sh
git add CHANGELOG.md
git diff --cached
git commit -m "docs: 更新 v1.0.1 发布记录"
git status
```

如果已在 VS Code 提交更新日志，直接执行 `git status`。看到 `working tree clean` 就可以继续。

### 2. 只在 Mac 上演练

```sh
npm run deploy -- --dry-run
```

两组横线都要保留。第一组 `--` 告诉 npm 把后面的参数交给部署工具，`--dry-run` 表示只演练。脚本在临时目录中用最新提交重新安装依赖、构建两个前端、运行后端测试并打包。可能需要联网下载依赖，**不会连接你的服务器**。

### 3. 给通过演练的提交取一个固定名字

```sh
git tag -a v1.0.1 -m "修复页面显示问题"
git log -1 --oneline --decorate
```

查看最新提交旁边是否同时出现 `HEAD` 和 `tag: v1.0.1`。例如 `abc1234 (HEAD -> main, tag: v1.0.1) docs: 更新 v1.0.1 发布记录`。打标签后不用再为标签提交一次。

这个名字叫 Git 标签。确认提交信息和你要发布的内容相符。创建标签后网站仍然运行原版本。已有同名标签时先核对，避免移动或覆盖已发布的标签。

### 4. 正式发布

```sh
npm run deploy -- v1.0.1
```

这条命令会实际修改服务器。工具会核对标签和当前提交，重新构建和测试，用 SSH 上传程序，安装独立依赖，检查数据库兼容性并备份。接着在服务器内部的 18081 端口试运行，验证通过才切换 `current` 并重启服务。

出现「上线并验证通过」后，再执行以下命令，并在浏览器确认刚才修改的功能。

```sh
npm run server:status
npm run server:check
```

**发布不上传本地数据库、爬虫快照或游戏图片。** 新增干员和装备素材时用 `npm run server:assets` 单独补传。若这次改了数据库表或迁移文件，普通发布会停止，请单独制定迁移和恢复方案。

## 新版出问题了，怎样切回去？

先运行 `npm run server:versions`。假设当前是 `v1.0.1`，列表里还有已知正常的 `v1.0.0`，才执行下面的切换。

```sh
npm run rollback -- v1.0.0
npm run server:status
npm run server:check
```

回滚会重启程序，继续使用现有数据库和图片。**回滚无法撤销误删的攻略。** 误删数据时先停止编辑，保留现有数据库和历史备份，另行恢复。

准备阶段失败时原版本继续运行。切换后检查失败时，工具会尝试切回原版本。如果网络中断、自动恢复失败，先检查状态和日志，再决定如何处理。已存在的版本也可以通过 `rollback` 再次切换过去，无需重新上传。

## 遇到报错怎么办？

| 看到的提示 | 下一步 |
|---|---|
| 找不到 package.json 或 Missing script | 用 VS Code 打开项目根目录，确认本地已有这套工具 |
| Permission denied 或连接超时 | 在 Mac 运行 `ssh lighthouse` 检查连接，成功后输入 `exit` 回到 Mac。脚本要求密钥可免交互使用 |
| 工作区有未提交的修改 | 执行 `git status`，检查并提交需要的改动 |
| 标签没有指向当前提交 | 比较 `git log -1` 和 `git show --no-patch 版本号`，确认打算发布哪次提交 |
| 版本已存在 | 先查看版本列表。切换已有版本用 rollback，发布修改过的代码用新标签 |
| 数据库结构或迁移文件有变化 | 暂停发布，保留线上数据库，先检查迁移方案 |
| 启动失败、网页显示 502 | 执行下面的日志命令，检查最近一次报错 |

```sh
npm run server:logs
```

这里显示最近 50 条应用日志，并继续显示新日志。按 `Ctrl + C` 退出查看。查看发布历史可在 Mac 运行 `ssh lighthouse 'tail -n 20 /opt/ark-stronghold/logs/deploy.log'`。

## HTTPS 和证书维护

日常发布、回滚和数据库同步的命令保持不变。使用包含新版健康检查的工作区执行命令，即使回滚到旧版程序也不要切回旧版部署脚本。旧脚本要求 HTTP 首页返回 200，遇到 308 会误判发布失败。发布包和程序回滚都不会改动 Nginx 或证书。

### 哪些请求会跳转？

| 入口 | 预期行为 |
|---|---|
| 公网 HTTP 80 | 玩家页面、图片和业务接口返回 308，跳转到固定站点的 HTTPS 地址，保留路径和查询参数 |
| 公网 HTTPS 443 | Nginx 加载公网 IP 证书，再转发给本机 FastAPI |
| 两个公网入口 | `/admin`、`/api/admin`、`/docs`、`/redoc`、`/openapi.json` 直接返回 404 |
| HTTP 的 `/.well-known/acme-challenge/` | 直接读取验证文件，文件不存在时返回 404。请持续放行 TCP 80 和 443 |
| 本机 8000 和试运行端口 18081 | 继续使用内部 HTTP。管理端仍通过 `npm run server:admin` 访问 |

### 如何检查续期？

[Let's Encrypt 的公网 IP 证书](https://letsencrypt.org/2026/03/11/shorter-certs-certbot)有效期约 6 天。服务器上的 Snap 定时器每天安排两次检查，按需续期。下列命令在 Mac 终端运行。

```sh
ssh lighthouse 'sudo /snap/bin/certbot certificates'
ssh lighthouse 'systemctl is-enabled snap.certbot.renew.timer && systemctl list-timers snap.certbot.renew.timer'
ssh lighthouse 'sudo journalctl -u snap.certbot.renew.service -n 30 --no-pager'
ssh lighthouse 'sudo journalctl -t ark-certbot -n 10 --no-pager'
```

证书详情中的 `Expiry Date` 为到期时间。若定时器停用、续期失败或证书临近过期，尽快检查 80 端口、验证目录和 `/var/log/letsencrypt/letsencrypt.log`。修复后可运行以下演练。演练使用测试环境，保留正式证书，并实际触发重载钩子。

```sh
ssh lighthouse 'sudo /snap/bin/certbot renew --dry-run --run-deploy-hooks --no-random-sleep-on-renew'
npm run server:check
```

检查模拟续期成功消息和 `ark-certbot` 重载日志。若证书已到续期时间，执行 `ssh lighthouse 'sudo /snap/bin/certbot renew'`，再核对到期时间。若证书已更新但重载失败，修复配置后执行 `ssh lighthouse 'sudo nginx -t && sudo systemctl reload nginx'`。

### 重建站点或更换公网 IP

以下是现有 Ubuntu 服务器的恢复步骤。先备份 `/etc/nginx/sites-available/ark-stronghold` 和旧钩子。不要提交证书或私钥。使用 `ssh lighthouse` 登录服务器，设置 `IP` 为真实公网 IPv4，示例地址不可直接使用。

1. 安装支持 IP Webroot 的 Certbot 5.4 或更新版本。当前使用 `sudo snap install --classic certbot`。创建目录 `sudo install -d -m 0755 /var/www/letsencrypt/.well-known/acme-challenge`。
2. 首次签发前，在 HTTP 站点中加入 [Nginx 模板](templates/nginx.conf) 的 ACME 验证位置，保留已有管理端限制。证书就绪前不要引用尚不存在的证书文件。每次改动后执行 `sudo nginx -t && sudo systemctl reload nginx`。
3. 先测试签发，成功后去掉 `--dry-run` 正式申请。首次注册按提示确认协议。

```sh
IP=192.0.2.1
sudo /snap/bin/certbot certonly --dry-run --preferred-profile shortlived --webroot -w /var/www/letsencrypt --ip-address "$IP"
```

4. 用实际 IP 替换模板中所有示例地址，核对 `certbot certificates` 给出的证书和私钥路径。确认 443 没有其他默认站点后，启用完整模板，检查并平滑重载 Nginx。
5. 核对 `/etc/letsencrypt/renewal-hooks/deploy/ark-stronghold-nginx`。该脚本由 root 持有，权限 0750。示例中的证书目录也要替换成实际路径。

```sh
#!/bin/sh
set -eu
[ "${RENEWED_LINEAGE:-}" = "/etc/letsencrypt/live/192.0.2.1" ] || exit 0
/usr/sbin/nginx -t
/usr/bin/systemctl reload nginx
/usr/bin/logger -t ark-certbot 'Renewal deploy hook reloaded nginx'
```

6. 确认定时器已启用，执行上面的续期演练和公网验证。公网 IP 改变时也要更新 Mac 上的 SSH 别名及可能设置的 `ARK_SITE_HOST`。

如需撤销跳转，先备份当前配置，再用 `/var/backups/ark-stronghold/pre-redirect-*/ark-stronghold` 中核对过的双协议配置恢复站点，执行 `sudo nginx -t && sudo systemctl reload nginx`。308 可能被浏览器缓存，可用 curl 核实。恢复双协议后新版检查会报告缺少跳转，重新启用跳转并通过检查后再发布。

## 想了解原理时再看

```text
/opt/ark-stronghold/
├── current -> releases/v1.0.0    当前使用的程序目录
├── releases/                    每个程序版本各占一个目录
├── shared/
│   ├── data/database/stronghold.db
│   ├── data/backups/
│   └── assets/                  各版本共同使用的图片
└── logs/deploy.log              发布和备份记录
```

`current` 像快捷方式，始终指向一个版本目录。systemd 负责启动这个目录里的程序，Nginx 把玩家的请求转交给它。换版本只需要切换这个链接并重启应用。根目录可能还保留首次部署的文件，日常不要往那里覆盖上传。

- [cli.py](cli.py) 在 Mac 上运行。需要 Git、Node.js 22.12+、npm、Python 3.9+、uv 和 SSH。默认使用 `~/.ssh/config` 里的 `lighthouse`。可通过 `ARK_SSH_HOST` 更换别名，站点域名与 SSH 地址不同时用 `ARK_SITE_HOST` 指定 Nginx 的主机名。
- [server.py](server.py) 通过 SSH 在已初始化的 Ubuntu 服务器上执行，依赖 Python 3.12、curl、`~/.local/bin/uv` 和现有 systemd 服务。切换时需能免交互执行 `sudo systemctl restart ark-stronghold`。数据库兼容检查只比较迁移文件和结构编号，仍需人工确认业务兼容性。
- [配置模板](templates/) 供重建服务器时参考，日常发布不写入这些配置。Nginx 模板中的 IP 是示例。线上已有 systemd 覆盖配置 `20-release.conf`，无需重复安装。
- 本地维护脚本的测试命令为 `uv run --project backend python -m unittest discover -s deploy`。测试使用临时目录和模拟服务，不会连接线上服务器。
