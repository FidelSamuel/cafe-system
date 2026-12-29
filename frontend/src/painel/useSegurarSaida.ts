import { useEffect, useEffectEvent } from 'react'

// Enquanto houver mudanças por guardar, as ligações do menu não mudam de tela sem
// perguntar, e o navegador avisa antes de fechar.
export function useSegurarSaida(porGuardar: boolean, aoTentarSair: () => void) {
  const tentou = useEffectEvent(aoTentarSair)

  useEffect(() => {
    if (!porGuardar) return
    const avisar = (evento: BeforeUnloadEvent) => evento.preventDefault()
    const segurar = (evento: MouseEvent) => {
      const alvo = evento.target instanceof Element ? evento.target : null
      if (!alvo?.closest('a[href^="#"]')) return
      evento.preventDefault()
      tentou()
    }
    window.addEventListener('beforeunload', avisar)
    document.addEventListener('click', segurar, true)
    return () => {
      window.removeEventListener('beforeunload', avisar)
      document.removeEventListener('click', segurar, true)
    }
  }, [porGuardar])
}
