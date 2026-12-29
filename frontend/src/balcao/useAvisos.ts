import { useEffect, useRef } from 'react'
import type { Chamada, PedidoDoBalcao } from './apiBalcao'
import type { Aviso } from './useSom'

const REPETIR = 60_000

type Situacao = { pedidos: PedidoDoBalcao[]; chamadas: Chamada[] } | null

// Avisa quando aparece um pedido ou uma chamada que ainda não tínhamos visto.
// Na primeira vez só toma nota: abrir a tela não é uma novidade.
export function useAvisos(situacao: Situacao, avisar: (aviso: Aviso) => void) {
  const vistos = useRef<Set<string> | null>(null)

  useEffect(() => {
    if (situacao === null) return
    const pedidos = situacao.pedidos.map((pedido) => `pedido ${pedido.id}`)
    const chamadas = situacao.chamadas.map((chamada) => `chamada ${chamada.id}`)
    const antes = vistos.current
    vistos.current = new Set([...(antes ?? []), ...pedidos, ...chamadas])
    if (antes === null) return

    if (chamadas.some((chave) => !antes.has(chave))) avisar('chamada')
    else if (pedidos.some((chave) => !antes.has(chave))) avisar('pedido')
  }, [situacao, avisar])

  // Enquanto uma mesa estiver à espera, volta a tocar de minuto a minuto. Se o
  // cliente chamar outra vez, a API junta tudo na mesma chamada: sem isto, o
  // balcão não dava por nada.
  const haChamadas = situacao !== null && situacao.chamadas.length > 0
  useEffect(() => {
    if (!haChamadas) return
    const relogio = window.setInterval(() => avisar('chamada'), REPETIR)
    return () => window.clearInterval(relogio)
  }, [haChamadas, avisar])
}
