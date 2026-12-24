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

export interface BannedGroup {
  covenant: Item
  operators: Item[]
}

export interface PlannerOptions {
  covenants: Item[]
  strategies: Item[]
}

export interface PlannerPayload {
  banned_covenants: number[]
  preferred_covenants: number[]
  disliked_covenants: number[]
  preferred_strategies: number[]
  disliked_strategies: number[]
}

export type BuildSort = 'recommended' | 'updated' | 'name'

export interface PlannerResult {
  groups: BannedGroup[]
  banned_count: number
  builds: BuildSummary[]
}

export type PreferenceTab = 'covenants' | 'strategies'
export type PreferenceMode = 'yes' | 'no'
export type Preferences = Record<PreferenceTab, Record<PreferenceMode, number[]>>

export interface PlannerSnapshot {
  bans: number[]
  prefs: Preferences
  tab: PreferenceTab
  mode: PreferenceMode
  search: string
  buildSearch: string
  sort: BuildSort
  showBans: boolean
  expanded: boolean
}
