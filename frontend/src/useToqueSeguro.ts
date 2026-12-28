import { useEffect, useRef } from 'react'

const ESPERA = 700

// Quando um botão aparece no lugar de outro, o segundo toque de um toque duplo
// cairia no botão novo. Durante um instante, esses toques são ignorados.
// "momento" muda sempre que os botões da tela mudam.
export function useToqueSeguro(momento: string) {
  const desde = useRef(0)

  useEffect(() => {
    desde.current = performance.now()
  }, [momento])

  return (acao: () => void) => {
    if (performance.now() - desde.current >= ESPERA) acao()
  }
}
