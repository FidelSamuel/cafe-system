import { chamar } from '../api'
import { comSessao } from '../balcao/apiBalcao'

export type EstadoDaTraducao = { enabled: boolean; missing: number }

// Traduzir um menu inteiro de uma vez demora mais do que um pedido normal.
const TEMPO_DE_TUDO = 90_000

export function buscarEstadoDaTraducao(
  sessao: string,
): Promise<EstadoDaTraducao> {
  return chamar('/translations', { headers: comSessao(sessao) })
}

export function traduzirAgora(sessao: string): Promise<unknown> {
  return chamar('/translations', {
    method: 'POST',
    headers: comSessao(sessao),
    signal: AbortSignal.timeout(TEMPO_DE_TUDO),
  })
}

type Textos = Record<string, unknown>

const limpo = (valor: unknown) => String(valor ?? '').trim()

// O que dizer por baixo de uma língua. Segue as regras da API (translation.py).
export function explicarTraducao(
  idioma: 'en' | 'es',
  campos: string[],
  inicio: Textos,
  agora: Textos,
  automaticas: string[],
  ligada: boolean,
): string | null {
  const intocadas = campos.filter((campo) => {
    const coluna = `${campo}_${idioma}`
    return (
      automaticas.includes(coluna) &&
      limpo(agora[coluna]) !== '' &&
      limpo(agora[coluna]) === limpo(inicio[coluna])
    )
  })
  const mudou = (campo: string) =>
    limpo(agora[`${campo}_pt`]) !== limpo(inicio[`${campo}_pt`])
  const falta = campos.some(
    (campo) =>
      limpo(agora[`${campo}_${idioma}`]) === '' &&
      (campo !== 'description' || limpo(agora.description_pt) !== ''),
  )

  if (intocadas.some(mudou)) {
    return ligada
      ? 'O português mudou. Ao guardar, traduz-se de novo.'
      : 'O português mudou. Ao guardar, esta tradução apaga-se.'
  }
  if (falta && ligada) return 'Deixe em branco: traduz-se sozinho ao guardar.'
  if (intocadas.length > 0) {
    return 'Tradução automática. Se a corrigir, fica a sua.'
  }
  return null
}
