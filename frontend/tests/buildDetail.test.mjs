import assert from 'node:assert/strict'
import test from 'node:test'
import { effectScope } from 'vue'
import { useBuildDetail } from '../src/features/build-detail/composables/useBuildDetail.ts'

function fixture(t) {
  const pending = []
  t.mock.method(globalThis, 'fetch', (url, init) => {
    const { promise, resolve, reject } = Promise.withResolvers()
    pending.push({ url, method: init.method, send: (data, status = 200) => resolve(Response.json(data, { status })), reject })
    return promise
  })
  const scope = effectScope()
  t.after(() => scope.stop())
  return { pending, scope, ...scope.run(() => useBuildDetail('42')) }
}

test('详情按玩法 ID 请求，网络失败后可以重试并清空错误', async t => {
  const { load, pending, guide, error } = fixture(t)
  const first = load()
  assert.equal(pending[0].url, '/api/planner/builds/42')
  assert.equal(pending[0].method, 'GET')
  pending[0].reject(new Error('offline'))
  await first
  assert.equal(error.value, '暂时无法加载玩法，请稍后重试')
  const retry = load()
  assert.equal(error.value, '')
  pending[1].send({ name: '测试玩法', stages: [] })
  await retry
  assert.equal(guide.value.name, '测试玩法')
})

test('玩法下架时显示对应提示', async t => {
  const { load, pending, error, guide } = fixture(t)
  const request = load()
  pending[0].send({ detail: '玩法不存在或已下架' }, 404)
  await request
  assert.equal(guide.value, undefined)
  assert.equal(error.value, '玩法不存在或已下架')
})

test('较早的请求失败不会覆盖后续成功结果', async t => {
  const { load, pending, guide, error } = fixture(t)
  const first = load()
  const second = load()
  pending[1].send({ name: '新结果' })
  await second
  pending[0].reject(new Error('timeout'))
  await first
  assert.equal(error.value, '')
  assert.equal(guide.value.name, '新结果')
})

test('退出详情后忽略迟到的响应', async t => {
  const { load, pending, scope, guide } = fixture(t)
  const request = load()
  scope.stop()
  pending[0].send({ name: '旧结果' })
  await request
  assert.equal(guide.value, undefined)
})
