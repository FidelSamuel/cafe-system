import type { ItemDoPainel } from './apiPainel'

// A previsão segue a língua em que se está a escrever: convém dizê-lo.
export const TITULO_DA_PREVISAO = {
  pt: 'É assim que o cliente vê',
  en: 'É assim que o cliente vê, em inglês',
  es: 'É assim que o cliente vê, em espanhol',
}

type Traduzivel = Pick<
  ItemDoPainel,
  | 'name_en'
  | 'name_es'
  | 'description_pt'
  | 'description_en'
  | 'description_es'
>

// Uma descrição só faz falta noutra língua se existir em português.
export function faltaTraduzir(item: Traduzivel, idioma: 'en' | 'es'): boolean {
  const semNome = !item[`name_${idioma}`]
  const semDescricao =
    Boolean(item.description_pt) && !item[`description_${idioma}`]
  return semNome || semDescricao
}

export function listarFaltas(item: ItemDoPainel): string[] {
  return [
    item.missing_allergens && 'alergénios',
    item.missing_recipe && 'receita',
    faltaTraduzir(item, 'en') && 'inglês',
    faltaTraduzir(item, 'es') && 'espanhol',
    item.image_url === null && 'foto',
  ].filter((falta) => falta !== false)
}

// Aceita "1,6", "1.60" ou "2" e devolve como a API quer: "1.60".
export function lerPreco(texto: string): string | null {
  const limpo = texto.replace('€', '').trim().replace(',', '.')
  return /^\d{1,6}(\.\d{1,2})?$/.test(limpo) ? Number(limpo).toFixed(2) : null
}

export function escreverPreco(preco: string): string {
  return preco.replace('.', ',')
}
