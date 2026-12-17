# Ark Stronghold Protocol

《明日方舟》「卫戍协议」的非官方局内玩法推荐工具。

[项目结构](STRUCTURE.md) · [玩家端与管理端设计规范](docs/design-system.md) · [共享主题变量](shared/src/styles/tokens.css)

玩家手动勾选当局被禁用的盟约，即可筛选仍能游玩的流派。还可以标记想玩和不想玩的大盟约，调整推荐顺序，查看推荐策略、玩法备注和攻略原文。

桌面端并排显示当局 Ban 位和被禁干员，下方以双列卡片展示推荐玩法。手机端点「选择」展开 Ban 位。展开「玩法偏好」可设置想玩或不想玩的盟约和策略。默认按推荐顺序排列，也可切换为最近更新或名称排序。

点击推荐卡片进入独立玩法详情页，可按回合切换阶段，查看核心干员、外援、新上阵干员、目标盟约人数和装备效果。通过页面返回按钮或浏览器后退可回到原来的推荐位置。分享 `/builds/{id}` 链接只分享玩法，不包含当局偏好或 Ban 位。

管理端的玩法列表支持按 ID 精确查找，或按名称搜索玩法、盟约、干员、外援、策略和装备。点击「缺少阶段」可快速找出待补充的攻略。「高级筛选」提供资料完整度、失效引用等检查。勾选后可以跨页批量启停或导出 JSON，修改筛选条件会清空勾选。

管理员可在勾选必需或推荐盟约时填写目标人数，按等阶或名称多选推荐装备，并按阶段维护上场干员、核心干员和运营说明。装备资料在「装备」中维护，修改后通过「版本发布」生效。

当前数据库版本为 v7。已有 v6 库直接执行迁移即可。低于 v6 的旧库需先按下文采集全量干员。从 v4 之前升级还需要含装备的规程快照。运行 `uv run --directory backend python migrate_db.py` 时会先自动备份。

目录规划、数据库设计和推荐规则见 [STRUCTURE.md](./STRUCTURE.md)。

## 本机启动

玩家端可从顶部进入[干员图鉴](http://127.0.0.1:8000/operators)，按阶级、职业、盟约和特质筛选局内干员，或切换到外援列表。点击干员卡片可查看详情和关联玩法。

已有依赖、数据库和素材时，在根目录执行 `npm start`，启动后打开 [玩家端](http://127.0.0.1:8000/) 或 [管理端](http://127.0.0.1:8000/admin/)。首次在本机设置管理员用户名及密码，登录会话在服务重启后失效。请勿将首次设置页面暴露到公网。

首次建库不会自动导入玩法。管理端新增玩法后立即生效，基础数据编辑需在「版本发布」中确认。被禁干员按所属的全部已禁盟约分组，组内按等阶降序排列，总数去重。

## 本地开发

使用 Node.js 22.12+ 和 uv，在根目录安装依赖。

```sh
npm ci
uv sync --directory backend --locked
uv sync --directory crawler --locked
```

在 macOS 或 Linux 的项目根目录运行以下命令，同时启动玩家端、管理端和后端，支持热更新。按一次 `Ctrl+C` 停止全部服务。请先停止占用 8000 端口的 `npm start`。

```sh
python3 dev.py
```

也可以按需单独启动各服务。爬虫始终独立运行。

| 模块 | 命令 | 访问地址或用途 |
|---|---|---|
| 玩家端 | `npm run dev` | http://localhost:5173/ |
| 管理端 | `npm run dev:admin` | http://localhost:5174/admin/ |
| 后端 | `uv run --directory backend uvicorn app.main:app --reload` | http://127.0.0.1:8000/docs |
| 爬虫 | `uv run --directory crawler python main.py --help` | [采集说明](./crawler/README.md) |

运行 `npm run build` 对两个前端执行类型检查和生产构建。

首次建库时，先按[采集说明](./crawler/README.md)生成规程快照、全量干员快照和图标，再运行 `uv run --directory backend python init_db.py`。脚本会创建 `data/database/stronghold.db`，已有数据库不会被覆盖。数据库、采集快照和图标均由 Git 忽略。

## 玩法备份与恢复

在管理端「玩法管理」点击「导出 JSON」，可选择全部（含停用）、当前筛选结果（跨页）或已勾选的玩法。「导入玩法」会先预览数量和逐项错误。确认后立即生效。只接受本项目的规程 v1 文件。旧版 ID 数组和第三方原始阵容 JSON 不能直接使用。

也可以在仓库根目录执行以下命令。默认路径为 `data/seeds/builds.json`，三个命令均支持追加 `-- --file 路径.json`。

```sh
# 在原库导出，替换本地同名种子文件
npm run builds:export

# 将文件复制到目标项目，先建库或升级至 v7，再检查并恢复
npm run builds:check
npm run builds:import
```

重复项按 UUID 识别，同名不同 UUID 会分别保留。默认跳过已有玩法。用 `npm run builds:check -- --mode overwrite` 预检覆盖结果，确认后运行 `npm run builds:import -- --mode overwrite`。覆盖前自动备份整个数据库至 `data/backups/`。选择 `--mode copy` 会给重复项生成新的 UUID，每次执行都会新增副本。导入不删除文件外的玩法。

种子文件仅包含玩法及其关联名称。先恢复对应的基础数据和图片，缺失引用会阻止整批导入。当前种子文件、原始攻略、数据库及备份均由 Git 忽略，换机前请另行保存。不要将包含管理员信息的数据库备份公开。详见[玩法交换格式](docs/build-transfer.md)。

## 维护手册

登录管理端，打开「维护手册」可查看新增干员、卫戍版本更新、装备与图标、备份与恢复和常见问题。命令在项目根目录运行，页面仅提供说明和复制。当前赛季为规程，跨赛季需先适配采集源与玩法文件校验。

## 外援干员

在仓库根目录运行以下命令，更新全量干员名单并补齐头像。建议先采集规程赛季图标，以便复用已有头像。

```sh
uv run --directory crawler python assist.py --fetch
```

名单保存在 `data/processed/assist_operators.json`，首次建库和升级至 v6 时导入。再次采集只更新文件。已有库可预览新增名单，确认后再同步。

```sh
uv run --directory backend python sync_operators.py
uv run --directory backend python sync_operators.py --apply
```

有新增时先备份至 `data/backups/`，再按 char_id 追加新干员并补齐同名局内干员的空关联。不会删除旧记录、覆盖既有资料或自动新增局内单位。管理端可在玩法和各阶段按职业或名称选择外援。局内干员正式停用后恢复外援资格，重新启用后退出候选名单。外援不参与 Ban 筛选和排序。详见[采集说明](./crawler/README.md#外援候选资料)。
