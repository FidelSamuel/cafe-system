const API_URL = 'http://localhost:8000'

export type Alergenio = {
  code: string
  name_pt: string
  name_en: string
  name_es: string
}

export type Categoria = {
  id: number
  name_pt: string
  name_en: string | null
  name_es: string | null
  sort_order: number
}

export type ItemCardapio = {
  id: number
  name_pt: string
  name_en: string | null
  name_es: string | null
  description_pt: string | null
  description_en: string | null
  description_es: string | null
  price: string
  image_url: string | null
  category: Categoria | null
  allergens: Alergenio[]
}

export async function buscarCardapio(): Promise<ItemCardapio[]> {
  const resposta = await fetch(`${API_URL}/public/menu`)
  if (!resposta.ok) {
    throw new Error(`A API respondeu ${resposta.status}`)
  }
  return resposta.json()
}