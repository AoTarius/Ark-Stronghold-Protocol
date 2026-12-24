import assert from 'node:assert/strict'
import test from 'node:test'
import { createPinia, storeToRefs } from 'pinia'
import { usePlannerStore } from '../src/features/planner/planner.store.ts'

function mockServer(t) {
  const requests = []
  t.mock.method(globalThis, 'fetch', async (url, init) => {
    requests.push({ url, payload: init.body && JSON.parse(init.body) })
    if (url === '/api/planner/options') {
      return Response.json({ covenants: [{ id: 7 }], strategies: [{ id: 4 }] })
    }
    return Response.json({
      groups: [{ operators: [{ id: 9 }] }, { operators: [{ id: 9 }, { id: 10 }] }],
      banned_count: 2, builds: [{ id: 3 }]
    })
  })
  return requests
}

test('同一应用共享当局数据，独立应用不会继承其他玩家的选择', () => {
  const app = createPinia()
  const home = usePlannerStore(app)
  const detail = usePlannerStore(app)
  const { bans, payload } = storeToRefs(detail)
  home.ban(7)
  home.prefer(2)
  assert.deepEqual(bans.value, [7])
  assert.deepEqual(payload.value.preferred_covenants, [2])
  const other = usePlannerStore(createPinia())
  assert.deepEqual(other.bans, [])
  assert.deepEqual(other.prefs.covenants.yes, [])
  detail.resetFilters()
  assert.deepEqual(home.bans, [])
})

test('历史快照可独立保存和恢复，返回已加载页面不重复请求', async t => {
  const requests = mockServer(t)
  const home = usePlannerStore(createPinia())
  home.ban(7)
  home.tab = 'strategies'
  home.mode = 'no'
  home.prefer(4)
  const saved = home.selection()
  const original = structuredClone(saved)
  home.resetFilters()
  assert.deepEqual(saved, original)

  const restored = usePlannerStore(createPinia())
  await restored.restore(saved)
  assert.deepEqual(restored.selection(), original)
  assert.deepEqual(requests.map(r => r.url), ['/api/planner/options', '/api/planner/recommend'])
  assert.deepEqual(requests[1].payload.disliked_strategies, [4])
  assert.deepEqual(requests[1].payload.banned_covenants, [7])
  restored.prefer(4)
  await restored.restore(saved)
  assert.equal(requests.length, 2)
  assert.deepEqual(restored.prefs.strategies.no, [])
  assert.deepEqual(saved, original)
})

test('刷新图鉴只请求被禁名单，随后首次进入推荐页仍能加载选项', async t => {
  const requests = mockServer(t)
  const app = createPinia()
  const catalog = usePlannerStore(app)
  const { restricted } = storeToRefs(catalog)
  await catalog.restoreCatalogBans([])
  assert.equal(requests.length, 0)
  await catalog.restoreCatalogBans([7])
  assert.deepEqual(requests.map(r => r.url), ['/api/planner/recommend'])
  assert.deepEqual(requests[0].payload.banned_covenants, [7])
  assert.deepEqual(restricted.value, new Set([9, 10]))
  const home = usePlannerStore(app)
  assert.equal(home.ready, false)
  await home.restore()
  assert.equal(home.ready, true)
  assert.deepEqual(home.covenants, [{ id: 7 }])
  await catalog.restoreCatalogBans([1])
  assert.deepEqual(home.bans, [7])
  assert.equal(requests.length, 3)
})
