# 玩家端与管理端设计规范

两端在根元素设置 `data-theme="electric"`，共用电光蓝配色、斜切导航、小圆角和游戏等阶色。玩家端突出推荐、阵容和特质，管理端突出筛选、表格和编辑动作。两端使用相同颜色、字体和交互反馈，布局密度按任务调整。

## 样式入口

两个应用的 `src/main.ts` 都在加载应用前导入 `@ark/shared/styles.css`。入口 [index.css](../shared/src/styles/index.css) 按以下顺序加载。

| 文件 | 职责 |
| --- | --- |
| [tokens.css](../shared/src/styles/tokens.css) | 统一定义颜色、字号、间距、圆角、阴影和控件尺寸 |
| [base.css](../shared/src/styles/base.css) | 页面底色、字体、图标、键盘焦点、复选框强调色和弹窗遮罩 |
| [controls.css](../shared/src/styles/controls.css) | 表单字段、单选下拉框、按钮与交互状态 |
| [avatars.css](../shared/src/styles/avatars.css) | 局内干员头像描边、阶级色映射和图鉴角标 |
| 各端 src/style.css | 导航、容器、各端默认布局和响应式规则 |
| 组件 scoped 样式 | 与具体内容有关的排版、业务状态和局部尺寸 |

## 颜色按用途选择

下表省略变量前缀 `--color-`。实际色值以 tokens.css 为准。改主题时先调整共享变量，新增颜色前确认已有用途无法覆盖。组件、内联 SVG 和渐变均使用变量，可使用 `currentColor`、`inherit`、`transparent` 或基于变量的 `color-mix()`。

| 用途 | 变量 | 使用场景 |
| --- | --- | --- |
| 页面和面板 | bg-page、bg-card、bg-raised | 页面底色、卡片和弹窗、表头与次级按钮 |
| 交互背景 | bg-control、bg-hover、bg-portrait | 输入区、悬停行和头像底板 |
| 文字 | text-primary、text-secondary、text-muted | 标题与关键数据、说明正文、辅助信息 |
| 边界 | border、border-control、border-hover、border-check | 分隔线、表单边界、悬停、复选框 |
| 主色 | primary、on-primary | 当前导航、选中项、焦点。实心主按钮使用 on-primary 深色文字 |
| 选中 | primary-bg、primary-border、primary-pressed | 勾选盟约、启用筛选、按压反馈 |
| 亮绿 | positive、positive-bg、positive-border | 想玩偏好、新上阵干员、已启用状态 |
| 红色 | danger、danger-bg、danger-border | Ban、排除、错误与不可用提示 |
| 金色 | warning、on-warning | 外援、精锐、待补充资料。金底标签使用 on-warning 文字 |

颜色之外保留文字、勾选、图标或下划线标识状态。使用原生选中语义，切换按钮同步 `aria-pressed`，导航和分页同步 `aria-current`。

### 图鉴详情标题

四类图鉴在 [catalog.css](../frontend/src/features/catalog/catalog.css) 中共用 `.section-labels`。同一组标题使用相同的字号、字重、内边距与圆角，背景宽度随标题文字变化。干员的普通与精锐效果位于「卫戍特质」下，使用同级 `h3`。装备、策略、盟约的详情分段使用同级 `h2`。颜色只区分用途，正文保持次级文字色。

| 标题用途 | 样式类 | 文字与背景变量（省略 `--color-`） |
|---|---|---|
| 普通效果、基础效果、策略指令名称、盟约效果 | `effect-basic` | `effect-basic`、`effect-basic-bg`（青绿） |
| 精锐效果、进阶效果、解锁条件 | `effect-advanced` | `effect-advanced`、`effect-advanced-bg`（金黄） |
| 装备描述、使用方式 | 默认 | `text-secondary`、`bg-raised`（中性灰） |
| 装备和策略备注、盟约补充说明 | `note` | `note`、`note-bg`（浅蓝） |

在 [catalog.ts](../frontend/src/features/catalog/catalog.ts) 的 `sections` 中按顺序提供标题、正文和可选的样式类。省略样式类时使用中性灰，正文为空则隐藏整段。调整配色时修改共享变量，保持干员列表的普通与精锐标识和详情一致。

### 干员阶级色

Ⅰ 至 Ⅵ 阶依次为灰、白、薄荷绿、青蓝、金黄、橙色。徽章数字使用 `--color-tier-1` 到 `--color-tier-6`，轮廓使用对应的 `-border` 变量。保留阶级数字，避免仅依赖颜色辨认。外援没有局内阶级时不套用阶级色。

这些颜色是游戏截图的近似值。分别取每个徽章数字和边框中最亮的 12 个像素，按通道取中位数，再从 Display P3 转成 sRGB。

局内干员头像统一使用 `tier-avatar` 与 `data-tier`。在 tokens.css 修改 `--avatar-tier-border-width`（默认 2px）和 `--avatar-tier-radius`（默认引用 6px 的 radius-sm）。小头像使用外描边，带核心标记的阶段阵容容器使用内边框。图鉴角标保留独立的 1px 细边。混合列表只给局内干员传入阶级，装备也有 tier 字段。

```vue
<img class="tier-avatar" :data-tier="op.tier" :src="'/assets/' + op.icon_path" :alt="op.name">
```

## 排版与尺寸

- 系统无衬线字体用于中文，ID 和回合编号可用 `--font-mono`。正文用 `--font-size-body`（14px），长文用 reading（15px），紧凑控件用 small（13px），辅助信息用 caption（12px）。micro（11px）限短标记。页面标题用 page（28px），移动端用 title-sm（21px），区块标题用 heading（18px）。
- 间距优先使用 `--space-1` 至 `--space-8`，每级 4px。图标与文字间距通常 8px，卡片内边距 16px 至 24px。密集表格、图标光学对齐和断点可局部微调。
- 圆角用 `--radius-xs`（4px）标记、sm（6px）按钮、md（8px）输入框、lg（12px）卡片和弹窗。圆点用 50%。卡片阴影使用 `--shadow-card`。
- 默认图标 16px。单选下拉框默认高 38px，右侧预留 32px 给箭头。紧凑筛选可以覆盖高度和垂直内边距，修改底色使用 `background-color`，避免清除箭头背景图。

## 控件与交互

- 主操作使用 `button.primary`，同一区域突出一个主要动作。图标按钮提供可访问名称，装饰图标不接收焦点。
- 保留原生 select、checkbox 和键盘操作。下拉菜单由系统绘制，强制颜色模式下使用系统箭头。复合搜索框将焦点样式转移到外框时必须保留可见反馈。
- 禁用控件使用原生 disabled。悬停仅对可操作项生效。弹窗、表格滚动区要检查焦点轮廓是否被裁切。
- 小屏优先换行、折叠次要筛选。宽表格在自身容器内横向滚动，保证操作列可达。

组件示例

```css
.filter[aria-pressed="true"] {
  color: var(--color-primary);
  background-color: var(--color-primary-bg);
  border-color: var(--color-primary-border);
  border-radius: var(--radius-sm);
  padding: var(--space-2) var(--space-3);
}
```

## 提交前检查

运行 `npm run check:styles`。根目录的 `npm run build` 也会先执行这项检查。脚本扫描两端及 shared 的 src 下的 Vue、CSS 和 SCSS 文件，检查常见颜色字面量、在主题外定义的颜色变量和找不到定义的变量引用。静态检查无法判断变量作用域、语义是否合适或实际视觉对比度。

修改共享样式后，在桌面与窄屏检查推荐页 Ban 与偏好、图鉴筛选与详情、管理端筛选表格和编辑弹窗。用 Tab 检查焦点，核对选中、禁用、空数据和错误状态。
