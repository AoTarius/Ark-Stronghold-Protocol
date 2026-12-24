import assert from 'node:assert/strict'
import test from 'node:test'
import { ref } from 'vue'
import { rounds, stageTitle, useBuildStages } from '../src/features/build-detail/composables/useBuildStages.ts'

test('轮次显示支持单轮、区间、只有起止之一和无轮次', () => {
  for (const [start_round, end_round, label] of [
    [1, 1, 'R1'], [2, 8, 'R2–8'], [9, null, 'R9 起'],
    [null, 10, '至 R10'], [null, null, '阶段 3']
  ]) {
    assert.equal(rounds({ start_round, end_round }, 2), label)
  }
})

test('阶段标题去掉序号与回合前缀，保留普通名称，空标题回退到阶段序号', () => {
  for (const [name, title] of [
    ['1·开局', '开局'], ['2·R2–R8 中期', '中期'], ['3·9-10回合 转型', '转型'],
    ['末期倒转', '末期倒转'], ['4·11~15', '阶段 4'], ['', '阶段 4']
  ]) assert.equal(stageTitle({ name }, 3), title)
})

test('局内干员排在外援前，保留核心标记且同 ID 不会产生重复的渲染键', () => {
  const core = { id: 7, is_core: true }
  const assist = { id: 7 }
  const stages = ref([{ operators: [core, { id: 3 }], assist_operators: [assist] }])
  const { lineup } = useBuildStages(stages)
  assert.deepEqual(lineup.value.map(op => [op.id, op.assist]), [[7, false], [3, false], [7, true]])
  assert.equal(lineup.value[0].is_core, true)
  assert.equal(new Set(lineup.value.map(op => op.key)).size, 3)
  assert.deepEqual(core, { id: 7, is_core: true })
  assert.deepEqual(assist, { id: 7 })
})

test('切换阶段同步更新阵容，空阵容不沿用上一阶段，忽略越界索引', () => {
  const stages = ref([
    { operators: [{ id: 1 }], assist_operators: [] },
    { operators: [], assist_operators: [] }
  ])
  const { index, stage, lineup, selectStage } = useBuildStages(stages)
  assert.equal(index.value, 0)
  selectStage(1)
  assert.equal(stage.value, stages.value[1])
  assert.deepEqual(lineup.value, [])
  for (const invalid of [-1, 2, 0.5]) {
    selectStage(invalid)
    assert.equal(index.value, 1)
  }
  selectStage(0)
  assert.equal(lineup.value[0].id, 1)
})

test('无阶段时没有当前阶段，阵容为空', () => {
  const { stage, lineup } = useBuildStages(ref([]))
  assert.equal(stage.value, undefined)
  assert.deepEqual(lineup.value, [])
})
