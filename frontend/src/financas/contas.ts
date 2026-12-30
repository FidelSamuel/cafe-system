import type { FormaDePagamento } from '../balcao/apiBalcao'
import type { Despesa, Margem, Pagamentos, TipoDeDespesa } from './apiFinancas'

export const FORMAS: { forma: FormaDePagamento; nome: string }[] = [
  { forma: 'cash', nome: 'Dinheiro' },
  { forma: 'card', nome: 'Multibanco' },
  { forma: 'mbway', nome: 'MB WAY' },
]

export const TIPOS: { tipo: TipoDeDespesa; nome: string }[] = [
  { tipo: 'compras', nome: 'Compras' },
  { tipo: 'renda', nome: 'Renda' },
  { tipo: 'pessoal', nome: 'Ordenados' },
  { tipo: 'servicos', nome: 'Contas' },
  { tipo: 'outro', nome: 'Outras' },
]

export function nomeDoTipo(tipo: TipoDeDespesa): string {
  return TIPOS.find((outro) => outro.tipo === tipo)?.nome ?? 'Outras'
}

// Soma em cêntimos inteiros: em euros, 0,1 + 0,2 dá 0,30000000000000004.
export function somar(valores: string[]): number {
  return (
    valores.reduce((soma, valor) => soma + Math.round(Number(valor) * 100), 0) /
    100
  )
}

export function resumirVendas(pagamentos: Pagamentos[]) {
  return {
    total: somar(pagamentos.map(({ total }) => total)),
    pedidos: pagamentos.reduce((soma, { orders }) => soma + orders, 0),
    porForma: FORMAS.map(({ forma, nome }) => ({
      nome,
      total: somar(
        pagamentos
          .filter(({ method }) => method === forma)
          .map(({ total }) => total),
      ),
    })),
  }
}

function simplificarNome(despesa: Despesa): string {
  return despesa.description.trim().toLocaleLowerCase('pt')
}

// Renda, ordenados e contas repetem-se todos os meses. O que se pagou no mês passado
// e ainda não está neste é, quase sempre, o que falta registar.
export function procurarEsquecidas(
  doMesPassado: Despesa[],
  desteMes: Despesa[],
): Despesa[] {
  const jaRegistadas = new Set(desteMes.map(simplificarNome))
  const faltam = new Map<string, Despesa>()
  for (const despesa of doMesPassado) {
    const nome = simplificarNome(despesa)
    const repete = ['renda', 'pessoal', 'servicos'].includes(despesa.category)
    // A API manda as mais recentes primeiro: fica a última vez que se pagou.
    if (repete && !jaRegistadas.has(nome) && !faltam.has(nome)) {
      faltam.set(nome, despesa)
    }
  }
  return [...faltam.values()]
}

export type LucroDoItem = Margem & { preco: number; custo: number; fica: number }

// Sem receita ou sem preços, o custo é desconhecido, e não zero.
export function separarMargens(margens: Margem[]) {
  const contas = margens.map((margem) => {
    const preco = Number(margem.price)
    const custo = Math.round(Number(margem.recipe_cost) * 100) / 100
    return { ...margem, preco, custo, fica: preco - custo }
  })
  const sabe = (item: LucroDoItem) =>
    Number(item.recipe_cost) > 0 && !item.missing_cost
  return {
    conhecidos: contas
      .filter(sabe)
      .sort((a, b) => a.fica / (a.preco || 1) - b.fica / (b.preco || 1)),
    semCusto: contas.filter((item) => !sabe(item)),
  }
}
