export interface Item {
  id: number
  name: string
  icon_path: string
  tier?: number
  type?: string
  is_bannable?: number
  command_name?: string
}
export async function api(path: string, data?: unknown, method = data === undefined ? 'GET' : 'POST') {
  const response = await fetch('/api/' + path, {
    method,
    headers: { 'Content-Type': 'application/json', 'X-Ark': 'admin' },
    body: JSON.stringify(data)
  })
  const result = await response.json()
  if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : '请检查输入内容')
  return result
}
