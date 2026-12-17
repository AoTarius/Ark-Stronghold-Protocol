import { Users, RefreshCw, Swords, Database, Wrench } from 'lucide-vue-next'
import type { Component } from 'vue'

type Step = { title:string; text:string; command?:string; writes?:boolean }
type Guide = { label:string; icon:Component; title:string; intro:string; steps:Step[]; verify:string }

export const guides:Guide[] = [
  {
    label:'新增干员', icon:Users, title:'明日方舟上线了新干员',
    intro:'先更新全量干员图鉴。只有本赛季也能在局内招募的干员，才需要再到「干员」中维护等阶、特质和盟约。',
    steps:[
      {title:'采集最新名单与头像', text:'从 PRTS「干员一览」更新名单，复用已有头像并补齐缺失图片。成功后生成 data/processed/assist_operators.json，数据库暂时不变。',
        command:'uv run --directory crawler python assist.py --fetch'},
      {title:'核对新增名单', text:'按 char_id 对照当前数据库，预览新增数量和名称。如果显示 0，先确认新干员已出现在 PRTS 和本地快照中。遇到同名冲突或改名时，先核对身份。',
        command:'uv run --directory backend python sync_operators.py'},
      {title:'确认后写入图鉴', text:'有新增时自动备份数据库，只追加新记录，不删除或覆盖旧资料。未关联的同名局内干员会自动关联。操作立即生效，无需版本发布。',
        command:'uv run --directory backend python sync_operators.py --apply',writes:true},
      {title:'判断是否属于局内干员', text:'仅作外援时到这里即可。若新加入局内池，在「干员」新增或重新启用对应记录，核对图鉴关联，填写职业、等阶、图标路径、特质和盟约，保存草稿后到「版本发布」发布。'}
    ],
    verify:'刷新玩家端「干员图鉴」，按名称搜索并确认头像。存在已启用局内关联的干员应从外援候选中消失，最后一个关联停用后恢复外援资格。'
  },
  {
    label:'卫戍版本更新', icon:RefreshCw, title:'卫戍协议更新或切换赛季',
    intro:'当前采集器绑定「规程」。同赛季平衡调整可直接从第 3 步采集。新赛季先核对来源和数据结构，不能直接用规程脚本覆盖旧资料。',
    steps:[
      {title:'保留更新前的版本', text:'先在「玩法」导出全部玩法，保留停用记录。另行备份数据库、assets、data/raw 和 data/processed，具体步骤见「备份与恢复」。'},
      {title:'新赛季先适配采集器', text:'在独立项目副本中核对 PRTS 新赛季的干员数据库、盟约报告、策略报告和装备数据库。由开发者检查 crawler/sources/prts/parser.py 的 BASE、URLS、分组和字段解析。若赛季名变化，还需更新玩法交换文件的赛季校验及相关界面。当前系统只维护一个生效赛季。'},
      {title:'重新采集四份报告', text:'确认数据源后运行。对照 data/processed/prts.json 检查干员等阶、盟约关联、策略、装备与图标。若同时有新干员，接着按「新增干员」同步全量图鉴。',
        command:'uv run --directory crawler python main.py --fetch --icons'},
      {title:'按依赖顺序维护基础数据', text:'采集只更新文件。已有库需在管理端逐项新增、编辑或停用。先发布新盟约，再让干员关联它们。维护干员、策略和装备后，在「版本发布」核对差异、填写版本名称并发布。发布前系统会自动备份数据库。'},
      {title:'复查旧玩法', text:'在「玩法 → 高级筛选」检查干员或外援失效的记录，核对盟约人数、推荐策略和装备。更新能沿用的玩法，停用不再适用的玩法。玩法保存立即生效。'}
    ],
    verify:'在玩家端检查新旧干员的局内与外援资格，选取一个变更过的盟约测试 Ban 结果，再打开相关玩法核对阶段阵容、特质和装备效果。'
  },
  {
    label:'装备与图标', icon:Swords, title:'更新装备数值或修复图标',
    intro:'仅改少量数值时，可直接在管理端编辑。需要从 PRTS 核对数据时，按下面的方式更新本地文件。',
    steps:[
      {title:'单独刷新装备报告', text:'其他三份报告沿用本地缓存。缓存缺失时改用「卫戍版本更新」中的完整采集命令。',
        command:'uv run --directory crawler python main.py --fetch-equipment --icons'},
      {title:'核对装备并发布', text:'对照 prts.json 中的 equipment，在「装备」核对等阶、售价、基础效果、进阶效果与备注。图标路径相对 assets 填写，例如 equipment/维式重锤.png。保存草稿后到「版本发布」确认。'},
      {title:'仅在旧图已变更时强制刷新', text:'普通 --icons 会跳过非空文件。以下命令会重新下载四份报告的全部对应图标，可能覆盖本地图片。先备份 assets，再按需执行。图片文件变化不受版本草稿控制。',
        command:'uv run --directory crawler python main.py --fetch --refresh-icons'}
    ],
    verify:'刷新管理端确认图标已显示，再打开引用该装备的玩法详情，核对效果。若是新装备，需要在玩法编辑页勾选「推荐装备」。'
  },
  {
    label:'备份与恢复', icon:Database, title:'备份玩法、迁移与恢复',
    intro:'玩法 JSON 用于跨库迁移。整库恢复还需要 SQLite 文件、图片和匹配的程序版本。备份含管理员信息，请保存在受控位置。',
    steps:[
      {title:'导出全部玩法', text:'也可使用「玩法 → 导出 JSON → 全部玩法」。以下命令会替换 data/seeds/builds.json，请先另存需要保留的旧文件。',
        command:'npm run builds:export'},
      {title:'保留完整副本', text:'停止后端写入并关闭数据库连接，复制 data/database 整个目录、assets、data/processed、data/raw 和 data/seeds 到带日期的独立目录。自动备份在 data/backups，仅包含数据库。Git 不保存这些数据文件。'},
      {title:'恢复玩法前先预检', text:'在已有对应基础数据的 v7 目标库中放好种子文件。按名称匹配干员、盟约、策略和装备。若有错误先修正，整批通过后再导入。',
        command:'npm run builds:check'},
      {title:'导入缺失玩法', text:'默认按 UUID 跳过已有玩法。需要覆盖时，建议在管理端预览并选择「备份后覆盖已有玩法」。原始第三方 JSON 不能直接导入。',
        command:'npm run builds:import',writes:true},
      {title:'需要回滚整库时', text:'先停服并另存当前数据库目录。在独立目录验证备份后，将备份库以 stronghold.db 放入干净的 data/database 目录，避免混用旧的 WAL 文件。恢复对应图片和代码版本，再重新启动服务。'}
    ],
    verify:'核对玩法总数、停用状态、阶段阵容和外援。整库恢复后还需检查管理端登录、基础数据和发布历史。'
  },
  {
    label:'常见问题', icon:Wrench, title:'采集失败或更新后没有变化',
    intro:'先确认问题出在采集文件、数据库还是页面显示。只执行对应问题下的命令。',
    steps:[
      {title:'全量头像下载中断',text:'使用最近一次缓存的干员名单继续下载，成功后重新预览新增名单。若没有缓存，回到「新增干员」重新采集。',
        command:'uv run --directory crawler python assist.py --resume'},
      {title:'需要离线核对报告',text:'用四份本地 HTML 重新解析并生成快照，不联网。若提示分组或字段异常，检查网页结构和解析器，不要发布错误数据。',
        command:'uv run --directory crawler python main.py --offline'},
      {title:'采集成功但玩家端没变化',text:'检查全量干员是否已执行 --apply，局内资料是否已发布，相关玩法是否启用。重启服务或重复建库都不会把新快照自动合并到已有库。'},
      {title:'代码升级后提示缺少字段',text:'确认已备份并停止服务。仅在数据库结构落后于代码时执行迁移。低于 v6 的库先准备全量干员快照，低于 v4 还需装备快照。迁移只处理结构升级，不能代替赛季更新。',
        command:'uv run --directory backend python migrate_db.py',writes:true}
    ],
    verify:'重新启动服务并刷新对应页面。若仍有异常，保留报错信息和更新前的备份，核对脚本使用的项目目录。'
  }
]
