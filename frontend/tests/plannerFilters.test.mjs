import test from 'node:test'
import assert from 'node:assert/strict'
import { ref } from 'vue'
import { usePlannerFilters } from '../src/features/planner/composables/usePlannerFilters.ts'

test('同一盟约的想玩与不想玩互斥，重复点击取消', () => {
  const { mode, prefs, prefer } = usePlannerFilters(ref([]))
  prefer(3)
  prefer(4)
  mode.value = 'no'
  prefer(3)
  assert.deepEqual(prefs.covenants, { yes: [4], no: [3] })
  prefer(3)
  assert.deepEqual(prefs.covenants, { yes: [4], no: [] })
})

test('禁用清除冲突偏好，不影响同 ID 的策略，解禁不恢复旧偏好', () => {
  const bans = ref([])
  const { tab, mode, prefer, ban, payload } = usePlannerFilters(bans)
  prefer(1)
  mode.value = 'no'
  prefer(2)
  tab.value = 'strategies'
  prefer(1)
  ban(1)
  ban(2)
  tab.value = 'covenants'
  prefer(1)
  assert.deepEqual(payload.value, {
    banned_covenants: [1, 2], preferred_covenants: [], disliked_covenants: [],
    preferred_strategies: [], disliked_strategies: [1]
  })
  ban(1)
  assert.deepEqual(bans.value, [2])
  assert.deepEqual(payload.value.preferred_covenants, [])
})

test('重置后清除全部选择并回到核心盟约与想玩模式', () => {
  const { tab, mode, prefer, resetFilters, payload } = usePlannerFilters(ref([1]))
  prefer(2)
  tab.value = 'strategies'
  prefer(3)
  mode.value = 'no'
  prefer(4)
  resetFilters()
  assert.equal(tab.value, 'covenants')
  assert.equal(mode.value, 'yes')
  assert.deepEqual(Object.values(payload.value), [[], [], [], [], []])
})
