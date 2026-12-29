import { useEffect, useId, useRef, type FormEvent, type ReactNode } from 'react'
import Icone from '../balcao/Icone'
import estilos from './Gaveta.module.css'

type Props = {
  titulo: string
  botao: string
  pronto: boolean
  ocupado: boolean
  problema: string | null
  aoConfirmar: () => void
  aoFechar: () => void
  children: ReactNode
}

// Um formulário curto que entra pela direita, por cima da página.
function Gaveta({
  titulo,
  botao,
  pronto,
  ocupado,
  problema,
  aoConfirmar,
  aoFechar,
  children,
}: Props) {
  const idDoTitulo = useId()
  const janela = useRef<HTMLDialogElement>(null)

  useEffect(() => {
    janela.current?.showModal()
  }, [])

  function submeter(evento: FormEvent) {
    evento.preventDefault()
    if (pronto && !ocupado) aoConfirmar()
  }

  return (
    <dialog
      ref={janela}
      className={estilos.gaveta}
      aria-labelledby={idDoTitulo}
      onClose={aoFechar}
    >
      <form onSubmit={submeter}>
        <header>
          <h2 id={idDoTitulo}>{titulo}</h2>
          <button
            type="button"
            aria-label="Fechar"
            onClick={() => janela.current?.close()}
          >
            <Icone nome="fechar" />
          </button>
        </header>
        <div className={estilos.meio}>
          {/* A página está tapada: o que correu mal tem de se ler aqui. */}
          {problema && (
            <p className={estilos.problema} role="alert">
              {problema}
            </p>
          )}
          {children}
        </div>
        <footer>
          <button type="submit" disabled={!pronto || ocupado}>
            <Icone nome="certo" />
            {ocupado ? 'A guardar…' : botao}
          </button>
        </footer>
      </form>
    </dialog>
  )
}

export default Gaveta
