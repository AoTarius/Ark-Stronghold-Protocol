import { BookOpen, Swords, ScrollText, Shield } from 'lucide-vue-next'

export const operatorBook = { path:'/operators', name:'干员图鉴', icon:BookOpen }
export const assistPath = operatorBook.path+'/assist'
export const operatorTabs = { [operatorBook.path]:'局内干员', [assistPath]:'外援干员' }

export const books = [
  operatorBook,
  { path:'/equipment', name:'装备图鉴', icon:Swords },
  { path:'/strategies', name:'策略图鉴', icon:ScrollText },
  { path:'/covenants', name:'盟约图鉴', icon:Shield },
]

export function matchBook(path:string) {
  return books.find(book=>path===book.path || path.startsWith(book.path+'/'))
}
