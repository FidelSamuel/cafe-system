import { useCallback } from 'react'
import { useDados } from '../useDados'
import { buscarDisponibilidade } from './apiBalcao'
import { sessaoTerminou } from './useBalcao'

const ATUALIZAR = 15_000

// Os itens do menu, para a tela Esgotados e para o aviso de que um doce acabou.
export function useItens(sessao: string, aoPerderSessao: () => void) {
  const buscar = useCallback(async () => {
    try {
      return await buscarDisponibilidade(sessao)
    } catch (erro) {
      if (sessaoTerminou(erro)) aoPerderSessao()
      throw erro
    }
  }, [sessao, aoPerderSessao])
  return useDados(buscar, ATUALIZAR)
}
