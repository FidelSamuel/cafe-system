import { useEffect, useRef } from 'react'
import { useIdioma } from '../idioma'
import estilos from './AindaAi.module.css'

// Qualquer toque na tela responde "sim": quem ouve os toques é o useInatividade.
function AindaAi() {
  const { textos } = useIdioma()
  const janela = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    janela.current?.showModal()
  }, [])

  return (
    <dialog
      ref={janela}
      className={estilos.janela}
      role="alertdialog"
      aria-labelledby="ainda-ai"
      aria-describedby="ainda-ai-ajuda"
    >
      <h2 id="ainda-ai" className={estilos.titulo}>
        {textos.aindaAi}
      </h2>
      <p id="ainda-ai-ajuda">{textos.aindaAiAjuda}</p>
      <button type="button" className={estilos.botao}>
        {textos.continuar}
      </button>
    </dialog>
  )
}

export default AindaAi
