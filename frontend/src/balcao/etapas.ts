import type { EstadoDoPedido } from '../api'
import type { NomeDoIcone } from './Icone'

export type Etapa = {
  estado: 'pending' | 'preparing' | 'ready'
  titulo: string
  icone: NomeDoIcone
  acao: string
  iconeDaAcao: NomeDoIcone
  seguinte: EstadoDoPedido
}

// Cada coluna da tela, por ordem. O botão do cartão leva o pedido à etapa seguinte.
export const ETAPAS: Etapa[] = [
  {
    estado: 'pending',
    titulo: 'Novos',
    icone: 'pedido',
    acao: 'Começar',
    iconeDaAcao: 'panela',
    seguinte: 'preparing',
  },
  {
    estado: 'preparing',
    titulo: 'A preparar',
    icone: 'panela',
    acao: 'Está pronto',
    iconeDaAcao: 'certo',
    seguinte: 'ready',
  },
  {
    estado: 'ready',
    titulo: 'Prontos',
    icone: 'levar',
    acao: 'Entreguei na mesa',
    iconeDaAcao: 'levar',
    seguinte: 'delivered',
  },
]
