import type { ItemCardapio } from './api'

// Os mesmos limites que a API aceita.
export const MAXIMO_POR_ITEM = 20
export const MAXIMO_NOTA = 200

export type Linha = {
  item: ItemCardapio
  quantidade: number
  nota: string
}

export type Acao =
  | { tipo: 'somar'; item: ItemCardapio }
  | { tipo: 'definir'; linha: Linha }
  | { tipo: 'quantidade'; id: number; quantidade: number }
  | { tipo: 'nota'; id: number; nota: string }
  | { tipo: 'retirar'; id: number }
  | { tipo: 'repor'; linha: Linha; indice: number }
  | { tipo: 'esvaziar' }
  | { tipo: 'devolver'; linhas: Linha[] }

export function mudarPedido(linhas: Linha[], acao: Acao): Linha[] {
  switch (acao.tipo) {
    case 'somar': {
      const existe = linhas.some((l) => l.item.id === acao.item.id)
      if (!existe) {
        return [...linhas, { item: acao.item, quantidade: 1, nota: '' }]
      }
      return linhas.map((l) =>
        l.item.id === acao.item.id
          ? { ...l, quantidade: Math.min(l.quantidade + 1, MAXIMO_POR_ITEM) }
          : l,
      )
    }
    case 'definir': {
      const existe = linhas.some((l) => l.item.id === acao.linha.item.id)
      if (!existe) return [...linhas, acao.linha]
      return linhas.map((l) =>
        l.item.id === acao.linha.item.id ? acao.linha : l,
      )
    }
    case 'quantidade':
      return linhas.map((l) =>
        l.item.id === acao.id ? { ...l, quantidade: acao.quantidade } : l,
      )
    case 'nota':
      return linhas.map((l) =>
        l.item.id === acao.id ? { ...l, nota: acao.nota } : l,
      )
    case 'retirar':
      return linhas.filter((l) => l.item.id !== acao.id)
    case 'repor': {
      const jaVoltou = linhas.some((l) => l.item.id === acao.linha.item.id)
      if (jaVoltou) return linhas
      return linhas.toSpliced(acao.indice, 0, acao.linha)
    }
    case 'esvaziar':
      return []
    case 'devolver': {
      // O pedido foi recusado: as linhas voltam, à frente do que entrou depois.
      const devolvidas = new Set(acao.linhas.map((l) => l.item.id))
      return [
        ...acao.linhas,
        ...linhas.filter((l) => !devolvidas.has(l.item.id)),
      ]
    }
  }
}

export function contarItens(linhas: Linha[]): number {
  return linhas.reduce((soma, linha) => soma + linha.quantidade, 0)
}

// Só para mostrar antes de enviar: quem decide o total é a API.
// Soma em cêntimos inteiros, porque 0.1 + 0.2 não dá 0.3 em JavaScript.
export function somarPrecos(linhas: Linha[]): string {
  const centimos = linhas.reduce(
    (soma, linha) => soma + emCentimos(linha.item.price) * linha.quantidade,
    0,
  )
  return (centimos / 100).toFixed(2)
}

export function multiplicarPreco(preco: string, quantidade: number): string {
  return ((emCentimos(preco) * quantidade) / 100).toFixed(2)
}

export function somarValores(valores: string[]): string {
  const centimos = valores.reduce((soma, valor) => soma + emCentimos(valor), 0)
  return (centimos / 100).toFixed(2)
}

function emCentimos(preco: string): number {
  return Math.round(Number(preco) * 100)
}
