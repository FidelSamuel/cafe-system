import { chamar } from '../api'
import { comSessao, enviar, type FormaDePagamento } from '../balcao/apiBalcao'
import { descarregar } from './descarregar'
import { primeiroDia, ultimoDia } from './meses'

export type TipoDeDespesa =
  | 'compras'
  | 'renda'
  | 'pessoal'
  | 'servicos'
  | 'outro'

export type Pagamentos = {
  day: string
  method: FormaDePagamento
  orders: number
  total: string
}

export type Despesa = {
  id: number
  description: string
  amount: string
  category: TipoDeDespesa
  expense_date: string
  note: string | null
}

export type DadosDaDespesa = Omit<Despesa, 'id'>

export type Margem = {
  menu_item_id: number
  name_pt: string
  price: string
  recipe_cost: string
  missing_recipe: boolean
  missing_cost: boolean
}

function ler<T>(sessao: string, caminho: string): Promise<T> {
  return chamar(caminho, { headers: comSessao(sessao) })
}

export function buscarPagamentos(
  sessao: string,
  desde: string,
  ate: string,
): Promise<Pagamentos[]> {
  return ler(
    sessao,
    `/finance/payments?start=${primeiroDia(desde)}&end=${ultimoDia(ate)}`,
  )
}

export function buscarDespesas(
  sessao: string,
  desde: string,
  ate: string,
): Promise<Despesa[]> {
  return ler(
    sessao,
    `/expenses?start=${primeiroDia(desde)}&end=${ultimoDia(ate)}`,
  )
}

export function buscarMargens(sessao: string): Promise<Margem[]> {
  return ler(sessao, '/finance/margins')
}

export function guardarDespesa(
  sessao: string,
  id: number | null,
  dados: DadosDaDespesa,
): Promise<unknown> {
  return id === null
    ? enviar('POST', '/expenses', dados, sessao)
    : enviar('PUT', `/expenses/${id}`, dados, sessao)
}

export function apagarDespesa(sessao: string, id: number): Promise<void> {
  return chamar(`/expenses/${id}`, {
    method: 'DELETE',
    headers: comSessao(sessao),
  })
}

export function descarregarContas(sessao: string, mes: string): Promise<void> {
  return descarregar(
    `/finance/report?month=${mes}`,
    comSessao(sessao),
    `Contas-${mes}.xlsx`,
  )
}
