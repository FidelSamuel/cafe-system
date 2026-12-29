import { chamar, type EstadoDoPedido, type TipoDeChamada } from '../api'

export type PedidoDoBalcao = {
  id: number
  table_number: number
  status: EstadoDoPedido
  notes: string | null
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

export type Mesa = { number: number; active: boolean }

export type FormaDePagamento = 'cash' | 'card' | 'mbway'

export type Disponibilidade = {
  id: number
  name_pt: string
  category_id: number | null
  category_name_pt: string | null
  image_url: string | null
  available: boolean
  missing_recipe: boolean
  // Unidades prontas. null: não se faz em fornadas, por isso não se contam.
  ready: number | null
}

export type Chamada = {
  id: number
  table_number: number
  kind: TipoDeChamada
  created_at: string
}

export function comSessao(sessao: string) {
  return { Authorization: `Bearer ${sessao}` }
}

export function enviar<T>(
  metodo: 'POST' | 'PUT' | 'PATCH',
  caminho: string,
  corpo: object,
  sessao?: string,
): Promise<T> {
  return chamar(caminho, {
    method: metodo,
    headers: {
      'Content-Type': 'application/json',
      ...(sessao && comSessao(sessao)),
    },
    body: JSON.stringify(corpo),
  })
}

export function entrar(
  email: string,
  senha: string,
): Promise<{ token: string }> {
  return enviar('POST', '/auth/login', { email, password: senha })
}

export type Conta = { email: string; role: 'admin' | 'staff' }

export function buscarConta(sessao: string): Promise<Conta> {
  return chamar('/auth/me', { headers: comSessao(sessao) })
}

export function sair(sessao: string): Promise<void> {
  return enviar('POST', '/auth/logout', {}, sessao)
}

export function buscarPedidosAbertos(
  sessao: string,
): Promise<PedidoDoBalcao[]> {
  return chamar('/orders?only_open=true', { headers: comSessao(sessao) })
}

export function buscarChamadas(sessao: string): Promise<Chamada[]> {
  return chamar('/calls', { headers: comSessao(sessao) })
}

export function mudarEstado(
  sessao: string,
  pedido: number,
  estado: EstadoDoPedido,
): Promise<unknown> {
  return enviar('PATCH', `/orders/${pedido}/status`, { status: estado }, sessao)
}

export function atenderChamada(
  sessao: string,
  chamada: number,
): Promise<unknown> {
  return enviar('POST', `/calls/${chamada}/attend`, {}, sessao)
}

export function buscarMesas(sessao: string): Promise<Mesa[]> {
  return chamar('/tables', { headers: comSessao(sessao) })
}

// "total" é o valor que o empregado viu. Se já não for esse, a API recusa.
export function receberMesa(
  sessao: string,
  mesa: number,
  forma: FormaDePagamento,
  total: string,
): Promise<unknown> {
  return enviar(
    'POST',
    `/tables/${mesa}/pay`,
    { payment_method: forma, expected_total: total },
    sessao,
  )
}

export function buscarDisponibilidade(
  sessao: string,
): Promise<Disponibilidade[]> {
  return chamar('/availability', { headers: comSessao(sessao) })
}

export function mudarDisponibilidade(
  sessao: string,
  item: number,
  disponivel: boolean,
): Promise<unknown> {
  return enviar(
    'PATCH',
    `/availability/${item}`,
    { available: disponivel },
    sessao,
  )
}
