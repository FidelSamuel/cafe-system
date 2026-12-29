import type { PedidoDoBalcao } from './apiBalcao'
import type { MesaDoBalcao } from './contas'

function juntar(partes: [number, string][]): string {
  return partes
    .filter(([quantos]) => quantos > 0)
    .map(([quantos, texto]) => `${quantos} ${texto}`)
    .join(', ')
}

export function resumirPedidos(pedidos: PedidoDoBalcao[]): string {
  const contar = (estado: string) =>
    pedidos.filter((pedido) => pedido.status === estado).length
  return (
    juntar([
      [contar('pending'), 'para começar'],
      [contar('preparing'), 'a preparar'],
      [contar('ready'), 'para levar à mesa'],
    ]) || 'Tudo tratado. Os pedidos novos aparecem aqui.'
  )
}

export function resumirMesas(mesas: MesaDoBalcao[]): string {
  const contar = (estado: string) =>
    mesas.filter((mesa) => mesa.estado === estado).length
  const [pagar, livres] = [contar('quer pagar'), contar('livre')]
  const ocupadas = mesas.length - livres
  return (
    juntar([
      [pagar, pagar === 1 ? 'quer pagar' : 'querem pagar'],
      [ocupadas, ocupadas === 1 ? 'ocupada' : 'ocupadas'],
      [livres, livres === 1 ? 'livre' : 'livres'],
    ]) || 'Ainda não há mesas registadas.'
  )
}
