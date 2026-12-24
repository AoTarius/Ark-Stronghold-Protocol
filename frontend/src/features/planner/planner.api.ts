import { api } from '@ark/shared'
import type { PlannerOptions, PlannerPayload, PlannerResult } from './planner.types'

export function getPlannerOptions(): Promise<PlannerOptions> {
  return api('planner/options')
}

export function getRecommendations(payload: PlannerPayload): Promise<PlannerResult> {
  return api('planner/recommend', payload)
}
