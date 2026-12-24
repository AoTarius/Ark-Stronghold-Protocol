import { api } from '@ark/shared'
import type { Guide } from './buildDetail.types'

export function getBuildDetail(id: string): Promise<Guide> {
  return api('planner/builds/' + id)
}
