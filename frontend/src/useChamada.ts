import { useEffect, useState } from 'react'
import {
  buscarChamadasDaMesa,
  chamarEmpregado,
  ErroDaApi,
  type TipoDeChamada,
} from './api'

// O botão volta ao normal quando o balcão atende. Se ninguém atender, passado
// este tempo pode-se chamar outra vez: a API responde 409 e mantém a primeira.
const TEMPO_CHAMADO = 300_000
const PERGUNTAR = 10_000

export type Chamada = 'parada' | 'a chamar' | 'chamado' | 'falhou'

export function useChamada(
  codigo: string,
  tipo: TipoDeChamada,
  aoPerderCodigo: () => void,
) {
  const [chamada, setChamada] = useState<Chamada>('parada')

  useEffect(() => {
    if (chamada !== 'chamado') return
    let ativo = true
    const limite = setTimeout(() => setChamada('parada'), TEMPO_CHAMADO)

    async function perguntar() {
      try {
        const porAtender = await buscarChamadasDaMesa(codigo)
        if (ativo && !porAtender.some((outra) => outra.kind === tipo)) {
          setChamada('parada')
        }
      } catch (erro) {
        if (!ativo) return
        if (erro instanceof ErroDaApi && erro.estado === 401) aoPerderCodigo()
        else console.error(erro)
      }
    }
    const relogio = setInterval(perguntar, PERGUNTAR)

    return () => {
      ativo = false
      clearTimeout(limite)
      clearInterval(relogio)
    }
  }, [chamada, codigo, tipo, aoPerderCodigo])

  async function chamar() {
    setChamada('a chamar')
    try {
      await chamarEmpregado(codigo, tipo)
      setChamada('chamado')
    } catch (erro) {
      const estado = erro instanceof ErroDaApi ? erro.estado : null
      if (estado === 401) {
        aoPerderCodigo()
      } else if (estado === 409) {
        // Já havia uma chamada à espera: para o cliente está tudo bem.
        setChamada('chamado')
      } else {
        console.error(erro)
        setChamada('falhou')
      }
    }
  }

  return { chamada, chamar }
}
