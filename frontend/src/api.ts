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
  // Alguém confirmou que não tem nenhum. Lista vazia, só por si, não o garante.
  allergen_free: boolean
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

export type LinhaEnviada = {
  menu_item_id: number
  quantity: number
  notes: string | null
}

export type EstadoDoPedido = 'pending' | 'preparing' | 'ready' | 'delivered'

export type PedidoDaMesa = {
  id: number
  order_number: string
  status: EstadoDoPedido
  created_at: string
  total: string
  items: {
    menu_item_id: number | null
    name: string
    quantity: number
    unit_price: string
    notes: string | null
  }[]
}

export type TipoDeChamada = 'assist' | 'bill'

export type Conta = {
  table_number: number
  total_due: string
  open_orders: number
}

// A API respondeu, mas recusou. Sem resposta nenhuma, o erro é de outro tipo.
export class ErroDaApi extends Error {
  readonly estado: number
  readonly esperar: number | null
  readonly detalhe: string | null

  constructor(
    estado: number,
    esperar: number | null = null,
    detalhe: string | null = null,
  ) {
    super(`A API respondeu ${estado}`)
    this.estado = estado
    this.esperar = esperar
    this.detalhe = detalhe
  }
}

const TEMPO_MAXIMO = 10_000

// Faz o pedido e transforma uma recusa da API num ErroDaApi.
export async function pedir(
  caminho: string,
  opcoes: RequestInit = {},
): Promise<Response> {
  const resposta = await fetch(`${API_URL}${caminho}`, {
    signal: AbortSignal.timeout(TEMPO_MAXIMO),
    ...opcoes,
  })
  if (!resposta.ok) {
    // Quando há tentativas a mais, a API diz quantos segundos faltam.
    const segundos = Number(resposta.headers.get('Retry-After'))
    const corpo = await resposta.json().catch(() => null)
    const detalhe = typeof corpo?.detail === 'string' ? corpo.detail : null
    throw new ErroDaApi(resposta.status, segundos || null, detalhe)
  }
  return resposta
}

export async function chamar<T>(
  caminho: string,
  opcoes: RequestInit = {},
): Promise<T> {
  const resposta = await pedir(caminho, opcoes)
  // 204 quer dizer "feito, sem nada para mostrar": não há JSON para ler.
  return resposta.status === 204 ? (undefined as T) : resposta.json()
}

// As fotos enviadas pelo painel estão na API; as outras, na pasta do site.
export function enderecoDaFoto(endereco: string): string {
  return endereco.startsWith('/photos/') ? `${API_URL}${endereco}` : endereco
}

export function buscarCardapio(): Promise<ItemCardapio[]> {
  return chamar('/public/menu')
}

export function buscarEventos(): Promise<Evento[]> {
  return chamar('/public/events?range=month')
}

export function buscarConta(codigo: string): Promise<Conta> {
  return chamar('/device/bill', { headers: { 'X-Device-Token': codigo } })
}

export function enviarPedido(
  codigo: string,
  chave: string,
  linhas: LinhaEnviada[],
): Promise<PedidoDaMesa> {
  return chamar('/device/orders', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Device-Token': codigo,
    },
    body: JSON.stringify({ client_key: chave, items: linhas }),
  })
}

export function buscarPedidos(codigo: string): Promise<PedidoDaMesa[]> {
  return chamar('/device/orders', { headers: { 'X-Device-Token': codigo } })
}

// As chamadas desta mesa que o balcão ainda não atendeu.
export function buscarChamadasDaMesa(
  codigo: string,
): Promise<{ kind: TipoDeChamada }[]> {
  return chamar('/device/calls', { headers: { 'X-Device-Token': codigo } })
}

export function chamarEmpregado(
  codigo: string,
  tipo: TipoDeChamada,
): Promise<unknown> {
  return chamar('/device/calls', {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Device-Token': codigo,
    },
    body: JSON.stringify({ kind: tipo }),
  })
}
