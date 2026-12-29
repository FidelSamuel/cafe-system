import type { Categoria, ItemCardapio } from './api'
import { nomeNoIdioma, type Idioma } from './idioma'

export type Escolha = 'tudo' | 'outros' | number

export function listarCategorias(itens: ItemCardapio[]): Categoria[] {
  const porId = new Map<number, Categoria>()
  for (const item of itens) {
    if (item.category) {
      porId.set(item.category.id, item.category)
    }
  }
  return [...porId.values()].sort(
    (a, b) =>
      a.sort_order - b.sort_order || a.name_pt.localeCompare(b.name_pt, 'pt'),
  )
}

export function simplificar(texto: string): string {
  return texto
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim()
}

function pertence(item: ItemCardapio, escolha: Escolha): boolean {
  if (escolha === 'tudo') return true
  if (escolha === 'outros') return item.category === null
  return item.category?.id === escolha
}

export function filtrarItens(
  itens: ItemCardapio[],
  escolha: Escolha,
  busca: string,
  idioma: Idioma,
): ItemCardapio[] {
  const procurado = simplificar(busca)
  return itens.filter(
    (item) =>
      pertence(item, escolha) &&
      simplificar(nomeNoIdioma(item, idioma)).includes(procurado),
  )
}
