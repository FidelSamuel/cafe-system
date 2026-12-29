import { chamar } from '../api'
import { comSessao, enviar } from '../balcao/apiBalcao'
import type { Medida } from './medidas'

export type Ingrediente = {
  id: number
  name: string
  unit: Medida
  stock: string
  min_stock: string
  cost_per_unit: string
  low: boolean
}

export type DadosDoIngrediente = {
  name: string
  unit: Medida
  min_stock: string
}

export type Produto = {
  id: number
  name_pt: string
  image_url: string | null
  stock_quantity: number
  recipe_yield: number
  recipe: {
    ingredient_id: number
    name: string
    unit: Medida
    per_unit: string
    stock: string
  }[]
}

export type Mudanca = {
  kind: 'ingredient' | 'item'
  id: number
  name: string
  unit: Medida
  type: 'entrada' | 'saida' | 'producao' | 'venda' | 'desperdicio' | 'ajuste'
  quantity: string
  note: string | null
  order_number: string | null
  created_by: string | null
  created_at: string
}

export type NovaCompra = {
  quantity: string
  total_paid: string | null
  add_expense: boolean
}

export type NovaReceita = {
  recipe_yield: number
  lines: { ingredient_id: number; quantity: string }[]
}

function ler<T>(sessao: string, caminho: string): Promise<T> {
  return chamar(caminho, { headers: comSessao(sessao) })
}

export function buscarIngredientes(sessao: string): Promise<Ingrediente[]> {
  return ler(sessao, '/ingredients')
}

export function buscarProdutos(sessao: string): Promise<Produto[]> {
  return ler(sessao, '/production')
}

export function buscarMudancas(sessao: string): Promise<Mudanca[]> {
  return ler(sessao, '/stock/history')
}

export function guardarIngrediente(
  sessao: string,
  id: number | null,
  dados: DadosDoIngrediente,
): Promise<Ingrediente> {
  return id === null
    ? enviar('POST', '/ingredients', dados, sessao)
    : enviar('PUT', `/ingredients/${id}`, dados, sessao)
}

export function registarCompra(
  sessao: string,
  ingrediente: number,
  compra: NovaCompra,
): Promise<unknown> {
  return enviar('POST', `/ingredients/${ingrediente}/entries`, compra, sessao)
}

export function contarIngrediente(
  sessao: string,
  id: number,
  contado: number,
): Promise<unknown> {
  return enviar(
    'POST',
    `/ingredients/${id}/count`,
    { counted: contado.toFixed(3) },
    sessao,
  )
}

export function contarProduto(
  sessao: string,
  id: number,
  contado: number,
): Promise<unknown> {
  return enviar('POST', `/menu-items/${id}/count`, { counted: contado }, sessao)
}

export function registarFornada(
  sessao: string,
  item: number,
  unidades: number,
): Promise<unknown> {
  return enviar(
    'POST',
    `/menu-items/${item}/production`,
    { quantity: unidades },
    sessao,
  )
}

export function guardarReceita(
  sessao: string,
  item: number,
  receita: NovaReceita,
): Promise<unknown> {
  return enviar('PUT', `/menu-items/${item}/recipe`, receita, sessao)
}
