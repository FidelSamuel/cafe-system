import type { EstadoDoPedido } from '../api'
import { multiplicarPreco, somarValores } from '../pedido'
import type { Chamada, Mesa, PedidoDoBalcao } from './apiBalcao'

export type EstadoDaMesa = 'livre' | 'quer pagar' | EstadoDoPedido

export type MesaDoBalcao = {
  numero: number
  estado: EstadoDaMesa
  total: string
  pedidos: PedidoDoBalcao[]
  chamadaDaConta: Chamada | null
}

// A mesa mostra o que falta fazer primeiro: um pedido novo pesa mais do que um pronto.
const PRIORIDADE: EstadoDoPedido[] = [
  'pending',
  'preparing',
  'ready',
  'delivered',
]

export function montarMesas(
  mesas: Mesa[],
  pedidos: PedidoDoBalcao[],
  chamadas: Chamada[],
): MesaDoBalcao[] {
  return mesas
    .map(({ number: numero, active }) => {
      const daMesa = pedidos.filter((p) => p.table_number === numero)
      const chamadaDaConta =
        chamadas.find((c) => c.table_number === numero && c.kind === 'bill') ??
        null
      const estado: EstadoDaMesa = chamadaDaConta
        ? 'quer pagar'
        : (PRIORIDADE.find((e) => daMesa.some((p) => p.status === e)) ??
          'livre')
      return {
        numero,
        active,
        estado,
        total: somarValores(daMesa.map((p) => p.total)),
        pedidos: daMesa,
        chamadaDaConta,
      }
    })
    .filter((mesa) => mesa.active || mesa.estado !== 'livre')
}

export type LinhaDaConta = { nome: string; quantidade: number; valor: string }

// O mesmo item pedido em duas vezes aparece numa só linha da conta.
export function juntarItens(pedidos: PedidoDoBalcao[]): LinhaDaConta[] {
  const linhas = new Map<string, LinhaDaConta & { preco: string }>()
  for (const item of pedidos.flatMap((pedido) => pedido.items)) {
    const chave = `${item.name} ${item.unit_price}`
    const quantidade = (linhas.get(chave)?.quantidade ?? 0) + item.quantity
    linhas.set(chave, {
      nome: item.name,
      preco: item.unit_price,
      quantidade,
      valor: multiplicarPreco(item.unit_price, quantidade),
    })
  }
  return [...linhas.values()]
}
