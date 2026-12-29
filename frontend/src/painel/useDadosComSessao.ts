import { useCallback } from 'react'
import { sessaoTerminou } from '../balcao/useBalcao'
import { useDados } from '../useDados'

const ATUALIZAR = 30_000

// O mesmo que useDados, mas volta à entrada quando a sessão termina.
// "buscar" tem de ser sempre a mesma função (definida fora, ou com useCallback).
export function useDadosComSessao<T>(
  buscar: () => Promise<T>,
  aoPerderSessao: () => void,
  versao = 0,
) {
  const comSessao = useCallback(async () => {
    try {
      return await buscar()
    } catch (erro) {
      if (sessaoTerminou(erro)) aoPerderSessao()
      throw erro
    }
    // Quando "versao" muda, a função é outra e o useDados vai buscar tudo de novo.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [buscar, aoPerderSessao, versao])
  return useDados(comSessao, ATUALIZAR)
}
