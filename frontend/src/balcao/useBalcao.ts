import { useCallback, useEffect, useState } from 'react'
import { ErroDaApi } from '../api'
import {
  buscarChamadas,
  buscarMesas,
  buscarPedidosAbertos,
  type Chamada,
  type Mesa,
  type PedidoDoBalcao,
} from './apiBalcao'

const INTERVALO = 5_000

type Situacao = {
  pedidos: PedidoDoBalcao[]
  chamadas: Chamada[]
  mesas: Mesa[]
  agora: number
}

export function sessaoTerminou(erro: unknown): boolean {
  return erro instanceof ErroDaApi && erro.estado === 401
}

// Pergunta à API de 5 em 5 segundos. Se falhar, mantém o que já estava na tela
// e avisa (semLigacao), para ninguém confiar numa lista parada.
export function useBalcao(sessao: string, aoPerderSessao: () => void) {
  const [situacao, setSituacao] = useState<Situacao | null>(null)
  const [semLigacao, setSemLigacao] = useState(false)
  const [vez, setVez] = useState(0)

  useEffect(() => {
    let ativo = true
    let relogio: number | undefined

    async function carregar() {
      try {
        const [pedidos, chamadas, mesas] = await Promise.all([
          buscarPedidosAbertos(sessao),
          buscarChamadas(sessao),
          buscarMesas(sessao),
        ])
        if (!ativo) return
        // A API manda os mais recentes primeiro; no balcão atende-se por ordem de chegada.
        setSituacao({
          pedidos: pedidos.reverse(),
          chamadas,
          mesas,
          agora: Date.now(),
        })
        setSemLigacao(false)
      } catch (erro) {
        if (!ativo) return
        if (sessaoTerminou(erro)) {
          aoPerderSessao()
          return
        }
        console.error(erro)
        setSemLigacao(true)
        // Mesmo sem ligação, os minutos de espera continuam a contar.
        setSituacao((antes) => antes && { ...antes, agora: Date.now() })
      }
      relogio = window.setTimeout(carregar, INTERVALO)
    }

    carregar()
    return () => {
      ativo = false
      window.clearTimeout(relogio)
    }
  }, [sessao, aoPerderSessao, vez])

  const recarregar = useCallback(() => setVez((v) => v + 1), [])

  return { situacao, semLigacao, recarregar }
}
