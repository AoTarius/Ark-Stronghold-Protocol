// 图鉴中的特性图标可能缺失，此时让 Vue 省略 src。
export function assetUrl(path?: string | null) {
  return path ? '/assets/' + path.replace(/^\/+/, '') : undefined
}
