import { computed, ref, type Ref } from 'vue'
import type { LineupUnit, Stage } from '../buildDetail.types'

export function rounds(s: Stage, i: number) {
  if (!s.start_round && !s.end_round) return '阶段 ' + (i + 1)
  if (!s.start_round) return '至 R' + s.end_round
  if (!s.end_round) return 'R' + s.start_round + ' 起'
  return 'R' + s.start_round + (s.end_round === s.start_round ? '' : '–' + s.end_round)
}

export function stageTitle(s: Stage, i: number) {
  const title = s.name.replace(/^\d+·(?:R?\d+[-–~]R?\d+(?:回合)?)?\s*/, '')
  return title || '阶段 ' + (i + 1)
}

export function useBuildStages(stages: Readonly<Ref<Stage[]>>) {
  const index = ref(0)
  const stage = computed<Stage | undefined>(() => stages.value[index.value])
  const lineup = computed<LineupUnit[]>(() => {
    const current = stage.value
    if (!current) return []
    return (['operators', 'assist_operators'] as const).flatMap(key =>
      current[key].map(unit => ({
        ...unit, key: key + unit.id, assist: key === 'assist_operators'
      })))
  })

  function selectStage(next: number) {
    if (Number.isInteger(next) && next >= 0 && next < stages.value.length) index.value = next
  }

  return { index, stage, lineup, selectStage }
}
