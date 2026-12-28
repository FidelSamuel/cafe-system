import { useEffect, useRef, type ReactNode } from 'react'
import { useIdioma } from '../idioma'
import estilos from './Janela.module.css'

type Props = {
  idDoTitulo: string
  aoFechar: () => void
  children: ReactNode
}

// Uma página por cima do menu, com o botão de voltar.
function Janela({ idDoTitulo, aoFechar, children }: Props) {
  const { textos } = useIdioma()
  const janela = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    janela.current?.showModal()
  }, [])

  return (
    <dialog
      ref={janela}
      className={estilos.janela}
      aria-labelledby={idDoTitulo}
      onClose={aoFechar}
    >
      <div className={estilos.topo}>
        <button
          type="button"
          className={estilos.voltar}
          onClick={() => janela.current?.close()}
        >
          ‹ {textos.voltar}
        </button>
      </div>
      {children}
    </dialog>
  )
}

export default Janela
