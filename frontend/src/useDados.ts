import { useEffect, useState } from 'react'

const TENTAR_DE_NOVO = 10_000
const ATUALIZAR = 60_000

export type Dados<T> =
  | { fase: 'a carregar' }
  | { fase: 'erro' }
  | { fase: 'pronto'; valor: T }

// Carrega ao abrir, volta a tentar se falhar e atualiza de tempos a tempos.
// "buscar" tem de ser sempre a mesma função (definida fora do componente).
export function useDados<T>(
  buscar: () => Promise<T>,
  intervalo: number = ATUALIZAR,
) {
  const [dados, setDados] = useState<Dados<T>>({ fase: 'a carregar' })
  const [vez, setVez] = useState(0)

  useEffect(() => {
    let ativo = true
    let relogio: number | undefined

    async function carregar() {
      let espera = intervalo
      try {
        const valor = await buscar()
        if (ativo) setDados({ fase: 'pronto', valor })
      } catch (erro) {
        console.error(erro)
        espera = TENTAR_DE_NOVO
        // Se já havia dados na tela, ficam os últimos que chegaram.
        if (ativo) {
          setDados((antes) =>
            antes.fase === 'pronto' ? antes : { fase: 'erro' },
          )
        }
      }
      if (ativo) relogio = window.setTimeout(carregar, espera)
    }

    carregar()
    return () => {
      ativo = false
      window.clearTimeout(relogio)
    }
  }, [buscar, intervalo, vez])

  return { dados, recarregar: () => setVez((v) => v + 1) }
}
