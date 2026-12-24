import type { Item } from '@ark/shared'

type Covenant = Item & { count: number | null }
type Unit = Item & { is_core?: boolean }
export type Stage = {
  name: string
  start_round: number | null
  end_round: number | null
  recommended_level: number | null
  description: string
  operators: Unit[]
  assist_operators: Unit[]
}
export type Guide = {
  name: string
  description: string | null
  notes: string | null
  source_platform: string | null
  source_url: string | null
  required_covenants: Covenant[]
  recommended_covenants: Covenant[]
  required_operators: Unit[]
  assist_operators: Unit[]
  recommended_strategies: Item[]
  recommended_equipment: (Item & { base_effect: string; advanced_effect: string | null })[]
  stages: Stage[]
}

export type LineupUnit = Unit & { key: string; assist: boolean }
