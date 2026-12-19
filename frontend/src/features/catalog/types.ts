import type { Item } from '@ark/shared'

type Entry = Item & { source_url: string | null }
export type Covenant = Entry & { activation_count:number; description:string; extra_description:string|null }
type Equipment = Entry & {
  tier:number; price:number; base_effect:string; advanced_effect:string|null
  description:string|null; notes:string|null
}
type Strategy = Entry & {
  category:'general'|'covenant'; initial_hp:number; command_name:string; command_type:string
  command_cost:number|null; description:string; unlock_condition:string|null; notes:string|null
}
export type Catalog = { equipment:Equipment[]; strategies:Strategy[]; covenants:Covenant[] }
export type Card = Entry & {
  group:string; meta:string; label:string; effect:string
  sections:[heading:string, text:string|null, tone?:'effect-advanced'|'note'][]
}

export type Operator = Item & {
  profession:string; subprofession:string|null; nation:string|null; faction:string|null
  tier?:number; trait_type?:string; trait_icon_path?:string
  trait_description?:string; trait_enhanced?:string; source_url?:string
  covenant_ids?:number[]; build_ids:number[]
}
export type Directory = Catalog & {
  operators:Operator[]; assists:Operator[]
  builds:{id:number; name:string}[]
}

export type Visit = (event:MouseEvent, path:string) => void
