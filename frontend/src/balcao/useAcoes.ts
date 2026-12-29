import { useState } from 'react'
import { ErroDaApi } from '../api'
import { sessaoTerminou } from './useBalcao'

export type Tratar = (
  chave: string,
  acao: () => Promise<unknown>,
) => Promise<boolean>

function explicar(erro: unknown): string {
  if (erro instanceof ErroDaApi && erro.estado === 409) {
    // Nos pagamentos a API diz o motivo exato, por exemplo "A conta mudou".
    return erro.detalhe && erro.detalhe !== 'Transição de estado inválida'
      ? erro.detalhe
      : 'Isso já foi tratado noutro aparelho. A lista está atualizada.'
  }
  // 413 e 422: a API percebeu o pedido, mas recusou o que lá vinha.
  if (erro instanceof ErroDaApi && [413, 422].includes(erro.estado)) {
    return erro.detalhe ?? 'Não ficou guardado. Reveja o que escreveu.'
  }
  if (erro instanceof ErroDaApi && erro.estado === 404) {
    return 'Isso já não existe. A lista está atualizada.'
  }
  return 'Não sabemos se ficou registado. Verifique a ligação e confirme na lista.'
}

// Tudo o que o balcão e o painel gravam passa por aqui: bloqueia o botão enquanto espera,
// explica o que correu mal e, no fim, vai buscar o estado verdadeiro à API.
export function useAcoes(aoMudar: () => void, aoPerderSessao: () => void) {
  const [aTratar, setATratar] = useState<string[]>([])
  const [problema, setProblema] = useState<string | null>(null)

  const tratar: Tratar = async (chave, acao) => {
    setATratar((antes) => [...antes, chave])
    setProblema(null)
    let correuBem = true
    try {
      await acao()
    } catch (erro) {
      if (sessaoTerminou(erro)) {
        aoPerderSessao()
        return false
      }
      console.error(erro)
      setProblema(explicar(erro))
      correuBem = false
    }
    setATratar((antes) => antes.filter((outra) => outra !== chave))
    aoMudar()
    return correuBem
  }

  return { aTratar, problema, tratar, esquecerProblema: () => setProblema(null) }
}
