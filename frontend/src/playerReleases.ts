export interface Release {
  version: string
  date: string
  items: string[]
}

// 只提取已发布的玩家端条目，构建产物不包含部署说明或草稿。
export function playerReleases(markdown: string): Release[] {
  const releases: Release[] = []
  let current: Release | undefined
  let playerSection = false
  for (const line of markdown.split(/\r?\n/)) {
    if (line.startsWith('## ')) {
      const match = /^## (v\d+\.\d+\.\d+) · (\d{4}-\d{2}-\d{2})$/.exec(line.trimEnd())
      current = match ? { version: match[1], date: match[2], items: [] } : undefined
      if (current) releases.push(current)
    }
    if (line.startsWith('#')) playerSection = line.trimEnd() === '### 玩家端'
    if (current && playerSection && line.startsWith('- ') && line.slice(2).trim()) {
      current.items.push(line.slice(2).trim())
    }
  }
  return releases.filter(release => release.items.length)
}
