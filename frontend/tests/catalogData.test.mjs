import assert from 'node:assert/strict'
import test from 'node:test'
import { useCatalogData } from '../src/features/catalog/composables/useCatalogData.ts'

test('图鉴激活与聚焦同时触发时共用一次 GET，结束后可以再次刷新', async t => {
  const first = Promise.withResolvers()
  const requests = []
  t.mock.method(globalThis, 'fetch', (url, init) => {
    requests.push([url, init.method])
    return requests.length === 1 ? first.promise : Response.json({ operators: [{ id: 2 }] })
  })
  const { load, data } = useCatalogData()
  const activation = load()
  const focus = load()
  assert.equal(activation, focus)
  assert.deepEqual(requests, [['/api/operators', 'GET']])
  first.resolve(Response.json({ operators: [{ id: 1 }] }))
  await focus
  assert.equal(data.value.operators[0].id, 1)
  await load()
  assert.equal(requests.length, 2)
  assert.equal(data.value.operators[0].id, 2)
})

test('图鉴请求失败后展示失败状态，重试时清除并加载数据', async t => {
  const responses = [Response.json({}, { status: 503 }), Response.json({ operators: [] })]
  t.mock.method(globalThis, 'fetch', async () => responses.shift())
  const { load, failed, data } = useCatalogData()
  await load()
  assert.equal(failed.value, true)
  assert.equal(data.value, undefined)
  const retry = load()
  assert.equal(failed.value, false)
  await retry
  assert.deepEqual(data.value, { operators: [] })
})
