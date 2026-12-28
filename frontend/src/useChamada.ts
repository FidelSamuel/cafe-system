import { useEffect, useState } from 'react'
import { chamarEmpregado, ErroDaApi, type TipoDeChamada } from './api'

// O tablet não sabe quando o empregado atendeu. Passado este tempo pode-se
// chamar outra vez; se a chamada ainda estiver à espera, a API responde 409.
const TEMPO_CHAMADO = 180_000

export type Chamada = 'parada' | 'a chamar' | 'chamado' | 'falhou'

export function useChamada(
  codigo: string,
  tipo: TipoDeChamada,
  aoPerderCodigo: () => void,
) {
  const [chamada, setChamada] = useState<Chamada>('parada')

  useEffect(() => {
    if (chamada !== 'chamado') return
    const relogio = setTimeout(() => setChamada('parada'), TEMPO_CHAMADO)
    return () => clearTimeout(relogio)
  }, [chamada])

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
