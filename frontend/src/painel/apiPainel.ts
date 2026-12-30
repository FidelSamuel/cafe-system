import { chamar, type Alergenio } from '../api'
import { comSessao, enviar } from '../balcao/apiBalcao'

export type ModoDeStock = 'none' | 'on_demand' | 'batch'

export type ItemDoPainel = {
  id: number
  name_pt: string
  name_en: string | null
  name_es: string | null
  description_pt: string | null
  description_en: string | null
  description_es: string | null
  category_id: number | null
  price: string
  stock_mode: ModoDeStock
  stock_quantity: number
  available: boolean
  missing_recipe: boolean
  allergen_free: boolean
  missing_allergens: boolean
  image_url: string | null
  // Os textos que a máquina traduziu, por exemplo "name_en".
  auto_translated: string[]
}

export type ItemCompleto = ItemDoPainel & {
  allergens: string[]
  // As quantidades são para "recipe_yield" unidades, não para uma.
  recipe_yield: number
  recipe: { ingredient_id: number; ingredient_name: string; quantity: string }[]
}

// Tudo o que se escreve no formulário. Vai sempre completo: a API substitui o item.
export type DadosDoItem = Omit<
  ItemCompleto,
  | 'id'
  | 'available'
  | 'stock_quantity'
  | 'missing_recipe'
  | 'missing_allergens'
  | 'auto_translated'
  | 'recipe_yield'
  | 'recipe'
>

export type CategoriaDoPainel = {
  id: number
  name_pt: string
  name_en: string | null
  name_es: string | null
  sort_order: number
  item_count: number
  auto_translated: string[]
}

export type DadosDaCategoria = Omit<
  CategoriaDoPainel,
  'id' | 'item_count' | 'auto_translated'
>

const TEMPO_DA_FOTO = 60_000

function ler<T>(sessao: string, caminho: string): Promise<T> {
  return chamar(caminho, { headers: comSessao(sessao) })
}

export function buscarItens(
  sessao: string,
  retirados: boolean,
): Promise<ItemDoPainel[]> {
  return ler(sessao, `/menu-items?archived=${retirados}`)
}

export function buscarItem(sessao: string, id: number): Promise<ItemCompleto> {
  return ler(sessao, `/menu-items/${id}`)
}

export function buscarCategorias(
  sessao: string,
): Promise<CategoriaDoPainel[]> {
  return ler(sessao, '/categories')
}

export function guardarCategoria(
  sessao: string,
  id: number | null,
  dados: DadosDaCategoria,
): Promise<unknown> {
  return id === null
    ? enviar('POST', '/categories', dados, sessao)
    : enviar('PUT', `/categories/${id}`, dados, sessao)
}

export function ordenarCategorias(
  sessao: string,
  ids: number[],
): Promise<void> {
  return enviar('PUT', '/categories/order', { ids }, sessao)
}

export function apagarCategoria(
  sessao: string,
  id: number,
  destino: number | null,
): Promise<void> {
  const para = destino === null ? '' : `?move_to=${destino}`
  return chamar(`/categories/${id}${para}`, {
    method: 'DELETE',
    headers: comSessao(sessao),
  })
}

export function buscarAlergenios(): Promise<Alergenio[]> {
  return chamar('/allergens')
}

export function guardarItem(
  sessao: string,
  id: number | null,
  dados: DadosDoItem,
): Promise<ItemCompleto> {
  return id === null
    ? enviar('POST', '/menu-items', dados, sessao)
    : enviar('PUT', `/menu-items/${id}`, dados, sessao)
}

export function mudarPreco(
  sessao: string,
  id: number,
  preco: string,
): Promise<unknown> {
  return enviar('PATCH', `/menu-items/${id}/price`, { price: preco }, sessao)
}

export function retirarItem(sessao: string, id: number): Promise<void> {
  return enviar('POST', `/menu-items/${id}/archive`, {}, sessao)
}

export function reporItem(sessao: string, id: number): Promise<void> {
  return enviar('POST', `/menu-items/${id}/restore`, {}, sessao)
}

export async function enviarFoto(
  sessao: string,
  ficheiro: File,
): Promise<string> {
  const { image_url } = await chamar<{ image_url: string }>('/photos', {
    method: 'POST',
    headers: { ...comSessao(sessao), 'Content-Type': ficheiro.type },
    body: ficheiro,
    // Uma foto grande num wifi fraco demora mais do que um pedido normal.
    signal: AbortSignal.timeout(TEMPO_DA_FOTO),
  })
  return image_url
}
