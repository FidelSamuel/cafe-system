import { useEffect, useState } from 'react'

const SEM_TOQUES = 5 * 60_000
const PARA_RESPONDER = 30_000

const SINAIS = ['pointerdown', 'wheel', 'click', 'keydown'] as const

// Só começa a contar depois do primeiro toque: um tablet parado e limpo
// não precisa de perguntar nada a ninguém.
export function useInatividade(aoAcabar: () => void): boolean {
  const [aPerguntar, setAPerguntar] = useState(false)

  useEffect(() => {
    let relogio: number | undefined
    let perguntando = false

    function contar(evento: Event) {
      // Com a pergunta aberta, espera pelo toque completo ("click"). Se fechasse
      // ao encostar o dedo, o resto do toque caía no que está por baixo.
      if (perguntando && !['click', 'keydown'].includes(evento.type)) return

      window.clearTimeout(relogio)
      perguntando = false
      setAPerguntar(false)
      relogio = window.setTimeout(() => {
        perguntando = true
        setAPerguntar(true)
        relogio = window.setTimeout(() => {
          perguntando = false
          setAPerguntar(false)
          aoAcabar()
        }, PARA_RESPONDER)
      }, SEM_TOQUES)
    }

    for (const sinal of SINAIS) window.addEventListener(sinal, contar)
    return () => {
      window.clearTimeout(relogio)
      for (const sinal of SINAIS) window.removeEventListener(sinal, contar)
    }
  }, [aoAcabar])

  return aPerguntar
}
