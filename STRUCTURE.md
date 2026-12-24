# 项目结构与设计

本文记录当前代码的目录职责、图鉴数据来源、玩法推荐规则与数据库结构。启动步骤见 [README](README.md)。

## 共享设计规范

玩家端和管理端通过 `@ark/shared/styles.css` 加载 [共享主题](shared/src/styles/tokens.css)。两端的颜色均通过 CSS 变量引用。控件、状态、排版与检查流程见[设计规范](docs/design-system.md)。根目录运行 `npm run check:styles` 可单独检查样式。

## 目录与职责

采用单仓库、前后端分离的组织方式。玩家端与管理端独立开发，共用后端和 SQLite 数据库。

```text
Ark-Stronghold-Protocol/
├── frontend/              # 玩家端，选择 Ban 位、设置偏好、查看玩法和四类图鉴
├── admin/                 # 管理端，维护基础数据、玩法和版本
├── shared/                # 两端共用的 Item 类型、接口客户端和主题样式
├── backend/
│   ├── app/
│   │   ├── api/           # public/ 公开查询，admin/ 管理员操作
│   │   ├── services/      # 玩法导入导出与校验（build_transfer.py）
│   │   ├── repositories/  # 预留，目前仅含 __init__.py
│   │   ├── schemas/       # 预留，目前仅含 __init__.py
│   │   └── core/          # 项目路径和 SQLite 连接
│   ├── migrations/         # 数据库结构变更
│   └── tests/              # 图鉴、玩法推荐、数据更新与交换测试
├── crawler/               # 离线采集、清洗与校验 PRTS 数据
├── data/
│   ├── seeds/             # 本地玩法交换文件，默认不纳入版本控制
│   ├── raw/               # 采集的原始页面
│   ├── processed/         # prts.json 规程快照、assist_operators.json 全量干员名单
│   ├── database/          # stronghold.db
│   └── backups/           # 发布前备份
├── assets/                # covenants/、operators/、strategies/、equipment/、traits/、assist_operators/ 图标
├── docs/                  # 开发计划、设计规范与玩法交换格式
├── scripts/               # 共享样式变量检查
├── dev.py                 # 同时启停玩家端、管理端和后端
├── README.md
└── STRUCTURE.md
```

技术栈为 Vue 3、TypeScript、Vite 和 Python FastAPI。后端和爬虫分别使用 uv 管理 Python 3.12 环境，各自保留 pyproject.toml 和 uv.lock。两个前端与 shared 通过 npm workspaces 管理。各端入口样式位于 `src/style.css`，页面局部样式写在 Vue 组件内。游戏图标由 FastAPI 从根目录 `assets/` 提供。前端的 `src/views/`、`src/router/`、`src/stores/` 等目录目前只有占位文件。

## 玩家图鉴

### 页面与数据流

[App.vue](frontend/src/App.vue) 通过 RouterView 展示当前页面。[routes.ts](frontend/src/router/routes.ts) 定义页面路由，[router/index.ts](frontend/src/router/index.ts) 管理导航和历史快照。玩家端在 [main.ts](frontend/src/main.ts) 注册 Vue Router 和 Pinia，推荐页、玩法详情和图鉴共用[当局推荐状态](frontend/src/features/planner/planner.store.ts)。[AppHeader.vue](frontend/src/layouts/AppHeader.vue) 展示顶部导航，组合更新日志和[使用说明](frontend/src/components/HelpDialog.vue)弹窗。图鉴代码集中在 [frontend/src/features/catalog/](frontend/src/features/catalog/)。

| 文件 | 职责 |
|---|---|
| [router/routes.ts](frontend/src/router/routes.ts) | 定义命名路由及导航元信息，生成顶部导航和干员子标签，向图鉴传入类别、标题和条目 ID |
| [assets.ts](frontend/src/utils/assets.ts) | 统一生成玩家端图片地址，缺少可选图标时省略图片地址 |
| [usePageTitle.ts](frontend/src/composables/usePageTitle.ts) | 管理玩家端页面标题，缓存页面停用后不再写入标题 |
| [CatalogPage.vue](frontend/src/features/catalog/CatalogPage.vue) | 在激活、聚焦和手动重试时触发加载，处理页面切换与各类卡片的筛选状态 |
| [catalog.api.ts](frontend/src/features/catalog/catalog.api.ts) | 请求图鉴数据并声明响应类型 |
| [useCatalogData.ts](frontend/src/features/catalog/composables/useCatalogData.ts) | 管理图鉴数据和失败状态，合并同时触发的请求 |
| [OperatorBook.vue](frontend/src/features/catalog/OperatorBook.vue) | 局内干员和外援的专用筛选、列表、详情及关联玩法 |
| [CatalogList.vue](frontend/src/features/catalog/CatalogList.vue)、[CatalogCard.vue](frontend/src/features/catalog/CatalogCard.vue) | 装备、策略和盟约共用的分组、搜索与卡片 |
| [CatalogDetail.vue](frontend/src/features/catalog/CatalogDetail.vue) | 共用详情分段、资料链接和盟约成员跳转 |
| [catalog.types.ts](frontend/src/features/catalog/catalog.types.ts)、[catalog.ts](frontend/src/features/catalog/catalog.ts) | 响应及卡片类型、各类别字段到展示内容的转换 |
| [catalog.css](frontend/src/features/catalog/catalog.css) | 限定在 `.book` 下的布局、标题、卡片样式和响应式规则 |

各列表路径追加 `/{id}` 即为详情页。开发时由 Vite 提供页面，生产构建由 [main.py](backend/app/main.py) 为列表和详情返回同一个玩家端入口。新增路径时需同时检查前端导航与后端直达路由，否则站内跳转可用时，刷新仍可能返回 404。

| 列表路径 | `GET /api/operators` 响应字段 | 关联规则 |
|---|---|---|
| `/operators` | `operators`、`covenants`、`builds` | `covenant_ids` 关联盟约，`build_ids` 关联玩法。可沿用推荐页的 Ban 状态 |
| `/operators/assist` | `assists`、`builds` | 取自 `available_assists` 视图，使用 `operator_catalog.id`，与局内干员 ID 独立 |
| `/equipment` | `equipment` | 按等阶降序、ID 升序展示。进阶效果为空时沿用基础效果 |
| `/strategies` | `strategies` | 按 `category` 筛选。消耗为 0 时显示 0，仅空值省略消耗 |
| `/covenants` | `covenants`、`operators` | 从局内干员的 `covenant_ids` 反查成员。保留被 Ban 的成员并标记，无关联记录时显示空状态 |

[operators.py](backend/app/api/public/operators.py) 在同一读事务中返回上述六组数据。干员关联玩法取自已启用玩法的必需干员、外援及各阶段名单，按玩法去重。图鉴进入详情时从已加载的数据中查找条目，切换筛选无需再次请求。页面重新获得焦点时会刷新图鉴数据。

### 后续扩展建议

以下是建议的拆分时机，目录树仍以上方现状为准。

- **再增加图鉴时**，先在 `router/routes.ts` 注册命名路由并配置标题和图标，在 `catalog.types.ts` 和 `catalog.ts` 补充类型与字段映射。符合现有卡片结构时直接复用列表和详情组件。同步补齐后端查询、直达路由和测试。仅两端都使用的类型和样式进入 `shared/`。
- **增加后端查询时**，可先把 `operators.py` 中的图鉴查询移到 `services/catalog.py`，保留现有公开路径和响应字段。若图鉴数据增长导致首次加载或焦点刷新变慢，再按类别拆接口，保留盟约到干员的关联查询。
- **修改管理端时**，玩法相关组件可随功能变更归入 `admin/src/features/builds/`。当前基础数据编辑、校验与发布集中在 [management.py](backend/app/api/admin/management.py)，若其他入口也需要发布逻辑，可沿用玩法交换的做法提取服务。

### 图鉴回归检查

1. 根目录执行 `npm run build`，检查共享样式、两端类型与生产构建。执行 `uv run --directory backend python -m unittest discover -s tests`，图鉴用例见 [test_planner.py](backend/tests/test_planner.py)。
2. 使用构建后的服务直接打开并刷新各类详情页，检查有效 ID、缺失 ID、空搜索结果，以及从详情返回后的筛选和滚动位置。
3. 从盟约进入干员详情，再返回原盟约。核对被禁标记、外援隔离和无成员盟约。检查装备进阶效果为空、策略零消耗和可选备注为空时的显示。

## 玩法推荐

**策略（Strategy）** 指游戏内可选择的策略，如森蚺。**玩法（Build）** 指玩家总结的流派，如二本云迹流。一条玩法可以推荐多个策略。

| 玩家端接口 | 用途 |
|---|---|
| `GET /api/planner/options` | 返回已启用的盟约和策略，包含 ID、名称、相对图标路径，以及盟约类型、排序和可 Ban 标记 |
| `POST /api/planner/recommend` | 一次返回按盟约分组的被禁干员、去重人数和排序后的可用玩法 |
| `GET /api/planner/builds/{id}` | 按需返回单个玩法的配置、目标人数、装备效果和各阶段阵容。不存在或已停用时返回 404 |

玩家端在 `/builds/{id}` 展示独立详情页。列表和详情共用浏览器历史记录，返回时恢复 Ban 位、偏好和滚动位置。详情页与悬浮窗共用当前阶段的阵容和运营说明。阵容按当前阶段名单展示，标记核心干员和外援。局内干员和外援使用各自的 ID 空间。无描述或备注的玩法也可进入详情。外部来源链接单独保留。

推荐请求接收五个 ID 数组，均只在当局生效。

- `banned_covenants` 包含被 Ban 的大盟约和小盟约。
- `preferred_covenants`、`disliked_covenants` 仅接受未被 Ban 的大盟约。
- `preferred_strategies`、`disliked_strategies` 表示想玩和不想玩的策略。

同一对象不能同时标为喜欢和不喜欢。

### 先筛选，再排序

[PlannerPage.vue](frontend/src/features/planner/PlannerPage.vue) 组合 Ban 位选择器、被禁干员列表、偏好面板和推荐结果。搜索词、排序和面板展开状态由页面维护。切换页面时保留推荐页实例，由路由模块管理历史快照和滚动位置。

[planner.store.ts](frontend/src/features/planner/planner.store.ts) 组合筛选和推荐请求逻辑，管理 Ban 位、偏好、基础选项、推荐结果和请求状态。玩法详情直接读取 Ban 位，干员图鉴和盟约详情读取去重后的被禁干员 ID。刷新图鉴时按需恢复禁用名单，首次进入推荐页再加载选项。历史快照只保存选择和页面状态，不保存接口结果。通过分享链接在新标签页打开玩法时不会带入当局选择。

- [usePlannerFilters.ts](frontend/src/features/planner/composables/usePlannerFilters.ts) 管理 Ban 位和互斥偏好，生成推荐请求参数。
- [usePlannerResults.ts](frontend/src/features/planner/composables/usePlannerResults.ts) 通过 [planner.api.ts](frontend/src/features/planner/planner.api.ts) 加载选项和推荐结果，按请求序号忽略过期响应，并汇总去重后的被禁干员 ID。
- [useBuildSearch.ts](frontend/src/features/planner/composables/useBuildSearch.ts) 在本地按玩法名称搜索、按更新时间或名称排序，保留后端返回的原始推荐顺序。

在仓库根目录运行 `npm run test:frontend` 可验证上述逻辑，测试用例见 [frontend/tests](frontend/tests/)。

[BuildCard.vue](frontend/src/features/planner/components/BuildCard.vue) 接收单条[玩法摘要](frontend/src/features/planner/planner.types.ts)，展示阵容和攻略来源。详情链接使用 RouterLink，支持新标签页打开。返回列表时由推荐页恢复卡片焦点。

[BuildDetailPage.vue](frontend/src/features/build-detail/BuildDetailPage.vue) 组合玩法说明、推荐配置和阶段阵容。详情模块在 [buildDetail.types.ts](frontend/src/features/build-detail/buildDetail.types.ts) 定义类型，在 [buildDetail.api.ts](frontend/src/features/build-detail/buildDetail.api.ts) 封装请求。详情页和悬浮窗共用 [StagePanel.vue](frontend/src/features/build-detail/components/StagePanel.vue)。

1. Ban 位选择器只列出已启用且允许被禁用的盟约（`is_enabled = 1` 且 `is_bannable = 1`）。后端按相同条件校验输入。不能被 Ban 的盟约仍参与干员归属判定。
2. 从已启用的干员中，根据当局 Ban 位和 `operator_covenants` 推算可用干员池。干员表不保存单独的 Ban 规则或当局禁用状态。
3. 只检查已启用的玩法。任一必需盟约已停用或被 Ban，或任一必需干员不可用，就排除该玩法。空数组表示该项没有限制。
4. 对剩余玩法，用必需大盟约和已启用的推荐策略分别匹配偏好。喜欢的提高排序，不喜欢的降低排序，每命中一项喜欢加 1 分，不喜欢减 1 分，同分按玩法 ID 升序。偏好不淘汰玩法。
5. 展示玩法、推荐策略、备注及可点击的攻略链接。推荐策略不作为硬性条件。

推荐盟约用于标记有助于改善体验的盟约，不参与筛选或排序。例如二本云迹流可将萨尔贡和乌萨斯设为推荐盟约。推荐接口给每个已启用的推荐盟约附加 `is_banned`。被 Ban 时，卡片底部将对应盟约图标置灰，并标注「已禁用」。

### 被禁干员展示

只为当局被 Ban 的盟约展示分组，左侧显示盟约图标，右侧按六阶到一阶展示属于该盟约的所有被禁干员，同阶按 ID 升序，头像由前端置灰。先判定实际被禁的干员，再按其所属的全部已禁盟约分组。例如同时禁用萨尔贡和精准时，鸿雪在两行均显示。同组内去重，跨组允许重复，总人数按干员 ID 去重。已停用的干员不计入当局被禁人数。

### 示例与规则边界

二本云迹流的必需盟约为空，必需干员只有云迹。按当前讨论采用的示例规则，云迹关联灵巧和奇迹。

| 本局禁用情况 | 云迹 | 二本云迹流 |
|---|---|---|
| 只禁灵巧 | 可用 | 保留 |
| 只禁奇迹 | 可用 | 保留 |
| 同时禁灵巧和奇迹 | 不可用 | 排除 |

同时禁灵巧和奇迹时，两行都展示云迹，总人数只计一次。玩法只引用云迹的 ID。若把灵巧和奇迹都写成必需盟约，就会在单禁时误删该玩法。拥有多个核心盟约时的判定仍需核实。

## SQLite 数据库

第一版共 11 张表。正式表维护当前数据，未发布的基础数据变更单独保存。赛季更替时复用已有记录，用 `is_enabled` 控制是否启用。除关联表外，各表均使用 INTEGER 主键 `id`。启用 SQLite 外键约束，布尔值用 0 和 1 表示，时间使用 ISO 8601 文本。

### 游戏基础数据

`operators`、`covenants`、`strategies` 和 `equipment` 共用以下字段。所有图标路径均相对于 `assets/`，例如 `operators/云迹.png`。

| 字段 | SQLite 类型 | 说明 |
|---|---|---|
| id | INTEGER | 主键，供其他记录引用 |
| name | TEXT | 正式名称，必填且在各自表内唯一，用于搜索和导入匹配 |
| icon_path | TEXT | 干员头像、盟约图标、装备图标或策略发起人头像的相对路径 |
| source_url | TEXT | PRTS 资料页链接 |
| is_enabled | INTEGER | 当前版本是否启用，与当局 Ban 位无关 |
| created_at、updated_at | TEXT | 创建与修改时间 |

#### operators 干员表

| 专有字段 | SQLite 类型 | 说明 |
|---|---|---|
| catalog_id | INTEGER | 外键关联 operator_catalog.id，同名自动关联，特殊单位可为空 |
| profession | TEXT | 职业，从职业图标识别 |
| tier | INTEGER | 干员等阶，取自页面的Ⅰ～Ⅵ阶分组 |
| trait_type | TEXT | 持续叠加、单次叠加、作战能力、整备能力或特异化 |
| trait_icon_path | TEXT | 特质类型图标的相对路径 |
| trait_description | TEXT | 强化箭头前的特质描述，无箭头时保存完整描述 |
| trait_enhanced | TEXT | 强化箭头后的描述，无强化段时为空 |

采集时只保留预设干员的正式名称和头像，忽略同一行的原型干员及其头像。搜索仅使用正式名称。

#### covenants 盟约表

| 专有字段 | SQLite 类型 | 说明 |
|---|---|---|
| type | TEXT | 按页面分组区分核心盟约（core）和附加盟约（secondary） |
| activation_count | INTEGER | 激活所需人数 |
| description | TEXT | 基础效果及额外触发条件与效果 |
| extra_description | TEXT | 分隔线后的机制说明，可为空 |
| is_bannable | INTEGER | 首次导入全部默认 1，后续由管理员将不可 Ban 的盟约设为 0 |
| sort_order | INTEGER | 仅盟约保留展示顺序，初始按页面顺序，管理员可调整为游戏内顺序 |

#### strategies 策略表

| 专有字段 | SQLite 类型 | 说明 |
|---|---|---|
| category | TEXT | 泛用型（general）或盟约型（covenant） |
| initial_hp | INTEGER | 初始生命值 |
| command_name | TEXT | 初始指令名称 |
| command_type | TEXT | 被动、点击或拖拽 |
| command_cost | INTEGER | 初始指令消耗，无消耗字段时为空，明确消耗 0 时存 0 |
| description | TEXT | 完整效果，保留指令升级、替换等说明 |
| unlock_condition | TEXT | 解锁条件，可为空 |
| notes | TEXT | 额外机制说明，可为空 |

#### equipment 装备表

| 专有字段 | SQLite 类型 | 说明 |
|---|---|---|
| tier | INTEGER | 装备等阶，1 至 6 |
| price | INTEGER | PRTS 标注的售价，非负 |
| base_effect | TEXT | 基础效果，必填。基础和进阶共用效果时在此保存全文 |
| advanced_effect | TEXT | 单独的进阶效果，共用时为空 |
| description | TEXT | 背景描述，可为空 |
| notes | TEXT | 合成限制、组合规则和机制备注，可为空 |

装备图标以正式名称保存，例如 `equipment/维式重锤.png`。管理端按名称搜索，玩法编辑时可按等阶跳转并多选。装备资料和其他基础数据共用版本草稿。

#### operator_covenants 干员盟约关联表

使用 `operator_id` 和 `covenant_id` 两个外键组成联合主键。按干员数据库的盟约列建立关联，盟约类型从 `covenants` 读取。盟约报告中的所属干员列表用于核对，绝技等没有常规名单的盟约不据此补造关联。

### builds 玩法表

第一版所有玩法信息存入一张表，每条玩法支持一个攻略来源。

| 字段 | SQLite 类型 | 说明 |
|---|---|---|
| id | INTEGER | 主键 |
| uuid | TEXT UNIQUE | v7 跨库标识，已有玩法迁移补齐，新玩法插入时生成，创建后不可更改 |
| name | TEXT | 玩法名称，必填 |
| required_covenants | TEXT | 必需盟约 ID 数组，默认 [] |
| recommended_covenants | TEXT | 推荐盟约 ID 数组，默认 []，与必需盟约互斥 |
| required_operators | TEXT | 必需干员 ID 数组，默认 [] |
| assist_operators | TEXT | 外援图鉴 ID 数组，默认 []，不区分重要性 |
| recommended_equipment | TEXT | 推荐装备 ID 数组，默认 []，在详情页展示，不参与玩家端筛选或排序 |
| recommended_strategies | TEXT | 推荐策略 ID 数组，按推荐顺序保存，默认 [] |
| covenant_targets | TEXT | 目标盟约及人数的 JSON 数组，默认 [] |
| stages | TEXT | 阶段阵容的有序 JSON 数组，默认 [] |
| description | TEXT | 玩法介绍 |
| notes | TEXT | 额外条件与备注，仅用于展示 |
| source_platform | TEXT | 攻略来源平台 |
| source_url | TEXT | 可跳转的攻略原文链接 |
| is_enabled | INTEGER | 是否对玩家展示 |
| created_at、updated_at | TEXT | 创建与修改时间 |

管理端编辑玩法时可选填以下两项，保存后立即生效，均不参与 Ban 筛选或偏好排序。

- `covenant_targets` 的每项包含 `covenant_id` 和正整数 `count`，每个盟约只记录一次。在必需盟约或推荐盟约中勾选后可直接填写目标人数。人数留空时不记录目标，取消勾选时移除该目标。
- `stages` 按数组顺序展示。每阶段填写名称 `name`，可选填起止回合 `start_round`、`end_round`（1–15）、商店等级 `recommended_level`（1–6）和运营说明 `description`。上场干员 `operators` 和阶段核心干员 `core_operators` 都是干员 ID 数组，核心干员必须属于该阶段上场阵容。移除上场干员时同时取消其阶段核心标记。

六个 ID 数组以 JSON 文本存储。SQLite 外键无法逐项校验数组中的 ID，后端保存时需检查数组格式、去重、确认引用存在且已启用。基础数据优先停用，停用前列出受影响的玩法供管理员检查。

### 玩法列表管理

`BuildManager.vue` 使用管理端已加载的数据在本地搜索、筛选、排序和分页，每页默认 20 条。搜索会覆盖阶段干员，必需干员筛选只看玩法的硬性条件。核心和附加盟约共同匹配必需盟约，可选包含推荐盟约。同类多选可切换任一或全部，不同筛选类别以及多项资料检查须同时满足。已启用的玩法可在新标签页预览。编辑完成后保留筛选和页码，剩余页数不足时回到最后一页。

表头复选框仅作用于当前页，选中后可扩展到全部筛选结果。翻页保留选择，修改筛选条件清空选择。支持导出全部、跨页筛选结果或勾选项。导出使用 UUID 和关联名称，导入先预览再确认。格式、接口和冲突策略见[玩法交换格式](docs/build-transfer.md)。

`POST /api/admin/builds/status` 接收整数数组 `ids` 和布尔值 `enabled`。后端去重并跳过状态相同的记录。启用前校验所有待启用玩法，停用允许失效引用。整个批次共用事务，逐条写入变更日志。

### 管理端生效规则

管理接口统一使用 `/api/admin/` 前缀并验证管理员身份。第一版不提供正式记录的物理删除。

| 操作 | 保存后的效果 |
|---|---|
| 新增、编辑、停用或重新启用玩法 | 直接写入 `builds`，提交后立即生效。删除玩法即设置 `is_enabled = 0`。操作日志的 `version_id` 为空 |
| 新增或修改干员、盟约、策略、装备及干员盟约关联 | 仅保存到版本草稿，包含启停、可 Ban 标记和排序调整。发布后统一生效 |

即时保存的玩法只能引用正式数据。草稿预览将变更叠加在正式数据上，玩家端不读取草稿。发布基础数据时保留期间对玩法的独立编辑。

管理端使用 GET /api/admin/setup 检查首位管理员状态，POST /api/admin/login 和 logout 管理会话。登录后通过 GET /api/admin/state 获取数据，POST /api/admin/save/{kind} 保存修改，DELETE /api/admin/changes/{change_id} 撤销草稿项，POST /api/admin/publish 统一发布。首次保存基础数据时自动创建版本草稿。

### 版本与管理

| 表 | 主要字段（省略 id） | 用途 |
|---|---|---|
| versions | version_code、title、description、source_url、status、published_at、created_by、created_at | 记录更新批次，版本号全局唯一 |
| admins | username、password_hash、nickname、role、is_enabled、last_login_at、created_at、updated_at | 管理员登录与权限，用户名唯一 |
| change_logs | version_id、admin_id、entity_type、entity_id、action、before_data、after_data、reason、source、created_at | 以 JSON 记录修改前后数据，日常编辑可不关联版本 |

#### version_changes 版本变更表

| 字段 | SQLite 类型 | 说明 |
|---|---|---|
| id | INTEGER | 主键 |
| version_id | INTEGER | 外键指向 versions.id，仅允许在 draft 版本中编辑 |
| entity_type | TEXT | operators、covenants、strategies 或 equipment。干员所属盟约用干员快照中的 covenant_ids 保存，与干员一起发布 |
| entity_id | INTEGER | 修改时填写正式记录 ID，新增时为空 |
| action | TEXT | create 或 update，停用属于 update |
| before_data | TEXT | 首次编辑时的正式数据 JSON 对象，新增时为空 |
| after_data | TEXT | 拟发布的完整数据 JSON 对象 |
| created_at、updated_at | TEXT | 创建和最近保存时间 |

同一版本对同一正式记录只保留一条修改。重复保存时保留原始快照，更新拟发布的数据和时间。撤销单项修改只移除该草稿条目。发布前按实体类型核对目标、引用和原始快照，遇到冲突停止发布。发布完成后保留变更明细供查阅。

数据库结构版本由 SQLite 的 `user_version` 管理，与游戏版本独立。首次建库运行 `uv run --directory backend python init_db.py`。已有数据库运行 `uv run --directory backend python migrate_db.py`，迁移前自动备份到 `data/backups/`。升级至 v4 时从 `data/processed/prts.json` 的 `equipment` 数组一次性导入装备，已有玩法的推荐装备统一留空。升级至 v5 时仅为玩法表增加盟约目标和阶段阵容，已有玩法的两个字段均为空数组。再次运行迁移不会覆盖已维护的资料。

## 数据采集与维护

基础资料来自 PRTS「规程」赛季的[盟约报告](https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/盟约报告)、[策略报告](https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/策略报告)、[装备数据库](https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/装备数据库)和[干员数据库](https://prts.wiki/w/卫戍协议·规程/PRTS盟约记录/干员数据库)。已核对采集快照、数据库字段、干员盟约关联及本地图标路径。素材使用许可仍需确认。

1. [爬虫](./crawler/README.md) 将原始页面缓存至 `data/raw/`，生成 `data/processed/prts.json`。首次建库直接导入快照。后续同步按表内正式名称匹配，将修改写入版本草稿并保留已有 ID。遇到改名先由管理员核对原记录，避免重复新增。同步时保留管理员设置的启用状态、可禁用标记和盟约排序，不覆盖人工录入的玩法或攻略来源。
2. 管理员登录后可新增策略、编辑玩法，或针对平衡性调整选择需要修改的字段。第一版以手动选择和编辑为主，自动对比采集结果、逐项勾选导入留待后续。
3. 发布前备份数据库，检查受影响的玩法。点击发布时，在同一事务中应用草稿中的全部基础数据和关联变更、记录 change_logs、将版本状态由 draft 改为 published 并写入发布时间。失败则整体回滚，草稿仍可编辑。
4. 玩家端只读取已发布的当前数据。第一版保留变更记录与备份，暂不提供历史赛季或版本切换。

所有管理接口由后端验证管理员身份和权限。数据库、备份和原始缓存不对外提供静态访问。

### v6 全量干员图鉴与外援

首次建库或升级至 v6 前，请先[采集全量名单及头像](./crawler/README.md#外援候选资料)。两种建库路径都会读取 `data/processed/assist_operators.json`。后续重新采集不会自动更新正式数据库。已有库通过 `backend/sync_operators.py` 预览，添加 `--apply` 参数备份并追加新干员。管理端「维护手册」的操作步骤集中维护在 `admin/src/maintenance.ts`，命令和赛季变更时需同步更新。

| 表或视图 | 用途 |
|---|---|
| `operator_catalog` | 整数主键 `id`，唯一的 `char_id` 和 `name`，另含 `icon_path`、`profession`、`subprofession`、`nation`、`faction` 与时间戳 |
| `operators` | 保留局内 ID、阶位、特质、盟约。按正式名称关联图鉴，名称不同时管理员可手动选择关联 |
| `available_assists` | 视图动态排除被任一已启用局内干员关联的图鉴记录。无需维护外援标记 |

局内干员的启停及关联变更在版本发布后生效。最后一个关联单位停用后恢复外援资格。重新启用时，已有玩法中失效的外援记录保留，玩家端自动隐藏，管理端提示移除。后台在保存时校验资格。

玩法和阶段各自以 `assist_operators` 存储有序、去重的 `operator_catalog.id` 数组，两处可以独立编辑。上场干员和核心干员仍使用 `operators.id`。玩家端展示玩法级外援头像与名称。当前外援不参与 Ban 判定、偏好评分和被禁干员统计。

2026-12-17 升级时导入 443 条图鉴记录，关联 142 名局内干员，另有两个特殊单位无关联。当前候选 301 名。迁移从原导入器写入的阶段缺失标记还原外援，成功关联后清理对应标记，未匹配名称保留。共补齐 33 套玩法的 38 个阶段，涉及 10 名外援。原始导入报告保留供核对。
