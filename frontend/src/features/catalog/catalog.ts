import type { Card, Catalog } from './catalog.types'

export const roman = ['', 'Ⅰ', 'Ⅱ', 'Ⅲ', 'Ⅳ', 'Ⅴ', 'Ⅵ']

export function catalogCards(category:string, data:Catalog):Card[] {
  if (category==='equipment') return data.equipment.map<Card>(e=>({
    ...e, group:roman[e.tier]+' 阶', meta:'售价 '+e.price, label:'基础效果', effect:e.base_effect,
    sections:[['进阶效果',e.advanced_effect || '与基础效果相同','effect-advanced'],['装备描述',e.description],['备注',e.notes,'note']]
  }))
  if (category==='strategies') return data.strategies.map<Card>(s=>({
    ...s, group:s.category==='general'?'通用策略':'盟约策略', meta:'初始生命值 '+s.initial_hp,
    label:s.command_name, effect:s.description.replace('【'+s.command_name+'】','').trim(),
    sections:[['使用方式',s.command_type+(s.command_cost==null?'':' · 指令消耗 '+s.command_cost)],
      ['解锁条件',s.unlock_condition,'effect-advanced'],['备注',s.notes,'note']]
  }))
  if (category==='covenants') return data.covenants.map<Card>(c=>({
    ...c, group:c.type==='core'?'核心盟约':'附加盟约', meta:c.activation_count+' 人激活',
    label:'盟约效果', effect:c.description, sections:[['补充说明',c.extra_description,'note']]
  }))
  return []
}
