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

export type Evento = {
  id: number
  title_pt: string
  title_en: string | null
  title_es: string | null
  description_pt: string | null
  description_en: string | null
  description_es: string | null
  event_date: string
  event_time: string | null
  image_url: string | null
}

async function buscar<T>(caminho: string): Promise<T> {
  const resposta = await fetch(`${API_URL}${caminho}`)
  if (!resposta.ok) {
    throw new Error(`A API respondeu ${resposta.status}`)
  }
  return resposta.json()
}

export function buscarCardapio(): Promise<ItemCardapio[]> {
  return buscar('/public/menu')
}

export function buscarEventos(): Promise<Evento[]> {
  return buscar('/public/events?range=month')
}