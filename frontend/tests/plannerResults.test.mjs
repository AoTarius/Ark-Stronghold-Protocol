import test from 'node:test'
import assert from 'node:assert/strict'
import { ref } from 'vue'
import { usePlannerFilters } from '../src/features/planner/composables/usePlannerFilters.ts'
import { usePlannerResults } from '../src/features/planner/composables/usePlannerResults.ts'

const options = { covenants: [{ id: 7 }], strategies: [{ id: 4 }] }
const result = {
  groups: [{ operators: [{ id: 5 }] }, { operators: [{ id: 5 }, { id: 8 }] }],
  banned_count: 2, builds: [{ id: 1 }]
}

// 显式控制返回顺序，无需启动后端或依赖计时器。
function fixture(t) {
  const pending = []
  t.mock.method(globalThis, 'fetch', (url, init) => {
    const { promise, resolve, reject } = Promise.withResolvers()
    pending.push({ url, init, send: data => resolve(Response.json(data)), reject })
    return promise
  })
  const filters = usePlannerFilters(ref([7]))
  return { pending, filters, ...usePlannerResults(filters.payload) }
}

test('加载选项后使用最新条件请求推荐，跨组去重被禁干员', async t => {
  const state = fixture(t)
  const loading = state.load()
  const [first] = state.pending
  assert.equal(first.url, '/api/planner/options')
  assert.equal(first.init.method, 'GET')
  state.filters.tab.value = 'strategies'
  state.filters.prefer(4)
  first.send(options)
  await new Promise(resolve => setImmediate(resolve))
  const second = state.pending[1]
  assert.equal(second.url, '/api/planner/recommend')
  assert.equal(second.init.method, 'POST')
  assert.deepEqual(JSON.parse(second.init.body), state.filters.payload.value)
  second.send(result)
  await loading
  assert.equal(state.ready.value, true)
  assert.equal(state.busy.value, false)
  assert.deepEqual(state.covenants.value, options.covenants)
  assert.deepEqual(state.strategies.value, options.strategies)
  assert.deepEqual(state.restricted.value, new Set([5, 8]))
})

test('过期推荐响应不能覆盖最新列表和图鉴标记', async t => {
  const state = fixture(t)
  const old = state.update()
  state.filters.ban(2)
  const latest = state.update()
  state.pending[1].send(result)
  await latest
  state.pending[0].send({ builds: [], groups: [], banned_count: 0 })
  await old
  assert.deepEqual(state.result.value, result)
  assert.equal(state.restricted.value.size, 2)
})

test('旧请求失败不显示错误，也不提前结束新请求的加载状态', async t => {
  const state = fixture(t)
  const old = state.update()
  const latest = state.update()
  state.pending[0].reject(new Error('旧请求失败'))
  await old
  assert.equal(state.busy.value, true)
  assert.equal(state.error.value, '')
  state.pending[1].send(result)
  await latest
  assert.equal(state.busy.value, false)
})

test('旧的选项请求返回后不再触发多余的推荐请求', async t => {
  const state = fixture(t)
  const old = state.load()
  const latest = state.update()
  state.pending[1].send(result)
  await latest
  state.pending[0].send(options)
  await old
  assert.equal(state.pending.length, 2)
  assert.deepEqual(state.result.value, result)
})

test('加载选项失败可重试，推荐请求失败时保留后端提示', async t => {
  const state = fixture(t)
  const failed = state.load()
  state.pending[0].reject(new Error('offline'))
  await failed
  assert.equal(state.ready.value, false)
  assert.match(state.error.value, /无法连接后端/)
  const retry = state.load()
  state.pending[1].send(options)
  await new Promise(resolve => setImmediate(resolve))
  state.pending[2].reject(new Error('偏好冲突'))
  await retry
  assert.equal(state.error.value, '偏好冲突')
  const recovery = state.update()
  state.pending[3].send(result)
  await recovery
  assert.equal(state.error.value, '')
  assert.equal(state.busy.value, false)
})
