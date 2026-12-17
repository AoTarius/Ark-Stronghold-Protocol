# PRTS 规程资料采集

在仓库根目录运行。必须显式选择数据来源，不传参数不会联网。

| 命令 | 行为 |
|---|---|
| `uv run --directory crawler python main.py --fetch` | 获取四份 HTML，解析并保存 JSON，图标只记录路径和来源 |
| `uv run --directory crawler python main.py --fetch --icons` | 同时补齐缺失的图标，跳过本地非空文件 |
| `uv run --directory crawler python main.py --fetch --refresh-icons` | 重新下载并替换所有对应图标 |
| `uv run --directory crawler python main.py --fetch-equipment --icons` | 仅下载[装备数据库](https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/装备数据库)页面，其他三页使用已有缓存，补齐快照中缺失的图标 |
| `uv run --directory crawler python main.py --offline` | 从本地四份 HTML 重新解析，脚本不请求网络 |

## 产物

- `data/raw/{operators,covenants,strategies,equipment}.html` 保留页面原文，供离线解析。
- `data/processed/prts.json` 是单份 UTF-8 快照，包含如下六个键。
  - `operators`、`covenants`、`strategies` 分别保存干员、盟约和策略数组。
  - `equipment` 保存装备名、图标路径、来源、等阶、售价、基础效果、进阶效果、背景描述和备注。遇到「基础&进阶」时只存一次效果，进阶字段留空。合成限制和特殊机制保存在备注里。
  - `operator_covenants` 按正式名称保存关联，例如 `{"operator_name":"云迹","covenant_name":"灵巧"}`。后续入库时再转换成外键。
  - `icons` 将每个相对路径映射至 PRTS 图片地址。路径以 `assets/` 为基准，分为 operators、covenants、strategies、equipment 和 traits 五类。
- 启用图片下载时写入对应的 PNG。页面和图片逐个替换，失败后已完成的文件仍保留。只有四页全部解析、关联校验和所选下载都成功后，才会原子替换 JSON 快照。

采集工具不连接 SQLite。盟约顺序取自网页，供首次导入参考。启用状态、是否允许被 Ban、数据库 ID 和时间戳由后端维护。手工修订请勿直接写入会被替换的快照。

## 外援候选资料

从 [PRTS 干员一览](https://prts.wiki/w/干员一览) 采集全量干员和标准尺寸头像。首次建库或升级到 v6 前需生成此快照。后端导入后按局内干员的关联与启用状态计算外援资格。爬虫仅更新本地文件。

| 命令 | 用途 |
|---|---|
| `uv run --directory crawler python assist.py --fetch` | 更新全量名单，下载缺失或损坏的头像 |
| `uv run --directory crawler python assist.py --resume` | 用现有页面缓存补齐头像，适合中断后重试 |
| `uv run --directory crawler python assist.py --offline` | 离线校验全部头像并重新生成 JSON |

### 采集顺序与校验

1. 首次采集建议先运行 `main.py --fetch --icons`，再运行 `assist.py --fetch`。两者可独立执行，先下载规程头像能减少重复下载。
2. `--fetch` 将名单页面缓存到 `data/raw/assist_operators.html`。下载中断后，使用 `--resume` 读取这份缓存，跳过已通过校验的图片。若页面缓存缺失，重新运行 `--fetch`。
3. 脚本优先复用 `assets/operators/` 中的同名头像，其余下载到 `assets/assist_operators/`。对于凯尔希等原图大于 180 像素的正方形头像，使用 PRTS 的 180 像素缩略图。
4. 全部图片通过 180 × 180 PNG 尺寸和数据块校验后，才会原子替换 `data/processed/assist_operators.json`。校验失败时保留旧快照。`--offline` 也会重新生成快照，全程不访问网络。

### 快照字段

顶层 `source_url` 指向干员一览，`operators` 数组中每条记录包含以下字段。

| 字段 | 含义 |
|---|---|
| `char_id`、`name` | PRTS 干员标识与正式名称 |
| `profession`、`subprofession` | 职业与分支 |
| `nation`、`faction` | 国家与游戏内阵营，原页面未提供时为空字符串 |
| `icon_url` | PRTS 原图地址，即使本地使用缩略图也保留原图地址 |
| `icon_path` | 相对于 `assets/` 的实际路径。复制或部署头像时需要同时考虑两个图片目录 |

2026-12-17 首次全量采集共 443 条记录，复用规程头像 142 张，新增 301 张，全部通过校验。该统计仅对应此次快照，后续以脚本实际输出为准。
