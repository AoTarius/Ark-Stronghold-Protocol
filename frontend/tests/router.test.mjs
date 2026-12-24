import assert from 'node:assert/strict'
import test from 'node:test'
import { createMemoryHistory, createRouter } from 'vue-router'
import { routes } from '../src/router/routes.ts'

// 在 Node 中用空组件替代异步 Vue 页面，保留真实路由匹配和导航行为。
function makeRouter() {
  return createRouter({
    history: createMemoryHistory(),
    routes: routes.map(route => route.component ? { ...route, component: {} } : route)
  })
}

test('推荐和玩法分享链接保留原地址及数字编号', () => {
  const router = makeRouter()
  assert.equal(router.resolve('/').name, 'planner')
  const detail = router.resolve('/builds/42/?source=share')
  assert.equal(detail.name, 'build')
  assert.equal(detail.params.id, '42')
  assert.equal(router.resolve({ name: 'build', params: { id: 42 } }).href, '/builds/42')
})

test('不同图鉴的同编号条目可以连续跳转，外援和局内干员分别匹配', async () => {
  const router = makeRouter()
  for (const base of ['/operators', '/operators/assist', '/equipment', '/strategies', '/covenants']) {
    const list = router.resolve(base)
    assert.equal(list.meta.catalog, true)
    assert.equal(list.name, base)
    assert.equal(await router.push(base + '/7/'), undefined)
    const detail = router.currentRoute.value
    assert.equal(detail.name, base)
    assert.equal(detail.params.id, '7')
    assert.deepEqual(detail.matched[0].props.default(detail), { path: base + '/7' })
  }
})

test('无效详情和未知路径回到推荐页', async () => {
  for (const path of ['/builds/foo', '/operators/assist/x', '/equipment/3/4', '/unknown']) {
    const router = makeRouter()
    await router.push(path)
    assert.equal(router.currentRoute.value.name, 'planner')
  }
})
