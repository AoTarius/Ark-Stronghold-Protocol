import assert from 'node:assert/strict'
import test from 'node:test'
import { assetUrl } from '../src/utils/assets.ts'

test('资源地址统一前缀并保留图标子目录和文件名', () => {
  assert.equal(assetUrl('operators/霜叶.png'), '/assets/operators/霜叶.png')
  assert.equal(assetUrl('/items/a.webp'), '/assets/items/a.webp')
})

test('缺少图标时不生成无效地址', () => {
  for (const path of [undefined, null, '']) assert.equal(assetUrl(path), undefined)
})
