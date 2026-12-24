import test from 'node:test'
import assert from 'node:assert/strict'
import { ref } from 'vue'
import { useBuildSearch } from '../src/features/planner/composables/useBuildSearch.ts'

function fixture() {
  const builds = ref([
    { name: '云迹 A', updated_at: '2026-12-01' },
    { name: '阿米娅', updated_at: '2026-12-02' },
    { name: '云迹 B', updated_at: '2026-12-03' }
  ])
  const search = useBuildSearch(builds)
  const names = () => search.sortedBuilds.value.map(build => build.name)
  return { ...search, builds, names }
}

test('搜索忽略大小写和首尾空格，支持无结果与清空', () => {
  const { buildSearch, names } = fixture()
  buildSearch.value = '  云迹 a '
  assert.deepEqual(names(), ['云迹 A'])
  buildSearch.value = '不存在'
  assert.deepEqual(names(), [])
  buildSearch.value = '   '
  assert.equal(names().length, 3)
})

test('名称、最近更新排序不改变原始推荐顺序', () => {
  const { sort, names } = fixture()
  sort.value = 'name'
  assert.deepEqual(names(), ['阿米娅', '云迹 A', '云迹 B'])
  sort.value = 'updated'
  assert.deepEqual(names(), ['云迹 B', '阿米娅', '云迹 A'])
  sort.value = 'recommended'
  assert.deepEqual(names(), ['云迹 A', '阿米娅', '云迹 B'])
})

test('切换 Ban 位产生新结果后沿用当前搜索和排序', () => {
  const { sort, buildSearch, names, builds } = fixture()
  sort.value = 'updated'
  buildSearch.value = '云迹'
  assert.deepEqual(names(), ['云迹 B', '云迹 A'])
  builds.value = builds.value.slice(0, 2)
  assert.deepEqual(names(), ['云迹 A'])
})
