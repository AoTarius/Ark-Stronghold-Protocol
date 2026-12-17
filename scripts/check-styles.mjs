import { readFileSync, readdirSync } from 'node:fs'
import { join } from 'node:path'

const roots = ['frontend/src', 'admin/src', 'shared/src']
const tokens = join('shared', 'src', 'styles', 'tokens.css')
const definitions = new Set()
const references = []
const errors = []

function scan(dir) {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    const file = join(dir, entry.name)
    if (entry.isDirectory()) {
      scan(file)
      continue
    }
    if (!/\.(vue|css|scss)$/.test(file)) continue
    const source = readFileSync(file, 'utf8')
    const location = match => file + ':' + source.slice(0, match.index).split('\n').length
    for (const m of source.matchAll(/(--[\w-]+)\s*:/g)) {
      if (file !== tokens && m[1].startsWith('--color-')) errors.push(location(m) + ' 请在 tokens.css 定义颜色')
      definitions.add(m[1])
    }
    for (const m of source.matchAll(/var\(\s*(--[\w-]+)/g)) references.push([m[1], location(m)])
    if (file === tokens) continue
    // 同时覆盖 Vue 模板的内联 SVG 属性。跳过 href="#abc" 和 url(#abc) 等锚点。
    const literal = /(?<!url\()(?<!href=["'])#(?:[\da-f]{3,4}|[\da-f]{6}|[\da-f]{8})\b|\b(?:rgba?|hsla?|hwb|oklch|oklab|lab|lch|color)\(|(?:color|background|fill|stroke)\s*[:=]\s*["']?(?:white|black|red|green|blue)\b/gi
    for (const m of source.matchAll(literal)) errors.push(location(m) + ' 请使用主题变量 ' + m[0])
  }
}
roots.forEach(scan)
for (const [name, where] of references) {
  if (!definitions.has(name)) errors.push(where + ' 未定义变量 ' + name)
}
if (errors.length) {
  console.error(errors.join('\n'))
  process.exitCode = 1
} else {
  console.log('样式检查通过，共 ' + definitions.size + ' 个变量，' + references.length + ' 处引用')
}
