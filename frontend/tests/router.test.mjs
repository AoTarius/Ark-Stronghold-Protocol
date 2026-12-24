import assert from 'node:assert/strict'
import test from 'node:test'
import { createMemoryHistory, createRouter } from 'vue-router'
import { navigation, operatorTabs, routes } from '../src/router/routes.ts'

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

test('主导航和干员子标签从路由表生成，详情沿用对应入口的高亮', () => {
  const router = makeRouter()
  assert.deepEqual(navigation.map(item => item.title), ['玩法推荐', '干员图鉴', '装备图鉴', '策略图鉴', '盟约图鉴'])
  assert.deepEqual(navigation.map(item => router.resolve({ name: item.name }).href),
    ['/', '/operators', '/equipment', '/strategies', '/covenants'])
  assert.deepEqual(operatorTabs, [
    { name: 'operators', title: '局内干员' },
    { name: 'assists', title: '外援干员' }
  ])
  assert.equal(router.resolve('/operators/assist/7').meta.navParent, 'operators')
  assert.equal(router.resolve('/builds/42').meta.navParent, 'planner')
})

test('图鉴命名路由兼容原分享地址，同编号跨图鉴跳转和返回列表均正确', async () => {
  const router = makeRouter()
  for (const [name, base, title] of [
    ['operators', '/operators', '干员图鉴'],
    ['assists', '/operators/assist', '干员图鉴'],
    ['equipment', '/equipment', '装备图鉴'],
    ['strategies', '/strategies', '策略图鉴'],
    ['covenants', '/covenants', '盟约图鉴']
  ]) {
    assert.equal(await router.push({ name, params: { id: 7 } }), undefined)
    assert.equal(router.currentRoute.value.path, base + '/7')
    const detail = router.resolve(base + '/7/?source=share')
    assert.equal(detail.name, name)
    assert.equal(detail.meta.catalog, true)
    const props = detail.matched[0].props.default
    assert.deepEqual(props(detail), { category: name, title, id: '7' })
    const list = router.resolve({ name })
    assert.equal(list.href, base)
    assert.deepEqual(props(list), { category: name, title, id: undefined })
  }
})

test('无效详情和未知路径回到推荐页', async () => {
  for (const path of ['/builds/foo', '/operators/assist/x', '/equipment/3/4', '/unknown']) {
    const router = makeRouter()
    await router.push(path)
    assert.equal(router.currentRoute.value.name, 'planner')
  }
})
