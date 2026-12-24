import type { Item } from '@ark/shared'

type Pact = Item & { count?: number | null }

export interface BuildSummary {
  id: number
  name: string
  updated_at: string
  description: string | null
  notes: string | null
  source_url: string | null
  source_platform: string | null
  recommended_covenants: (Pact & { is_banned: boolean })[]
  required_covenants: Pact[]
  required_operators: Item[]
  assist_operators: Item[]
  recommended_strategies: Item[]
}
