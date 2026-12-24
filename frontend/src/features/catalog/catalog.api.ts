import { api } from '@ark/shared'
import type { Directory } from './catalog.types'

export function getCatalog(): Promise<Directory> {
  return api('operators')
}
