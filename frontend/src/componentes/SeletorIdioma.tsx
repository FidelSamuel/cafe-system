import type { ReactNode } from 'react'
import { useIdioma, type Idioma } from '../idioma'
import estilos from './SeletorIdioma.module.css'

type Props = {
  aoEscolher: (idioma: Idioma) => void
}

const OPCOES: { valor: Idioma; nome: string; bandeira: ReactNode }[] = [
  {
    valor: 'pt',
    nome: 'Português',
    bandeira: (
      <>
        <rect width="60" height="40" fill="#da291c" />
        <rect width="24" height="40" fill="#046a38" />
        <circle cx="24" cy="20" r="8" fill="#f7c948" />
      </>
    ),
  },
  {
    valor: 'en',
    nome: 'English',
    bandeira: (
      <>
        <rect width="60" height="40" fill="#012169" />
        <path d="M0 0L60 40M60 0L0 40" stroke="#ffffff" strokeWidth="9" />
        <path d="M0 0L60 40M60 0L0 40" stroke="#c8102e" strokeWidth="3.5" />
        <path d="M30 0V40M0 20H60" stroke="#ffffff" strokeWidth="13" />
        <path d="M30 0V40M0 20H60" stroke="#c8102e" strokeWidth="7" />
      </>
    ),
  },
  {
    valor: 'es',
    nome: 'Español',
    bandeira: (
      <>
        <rect width="60" height="40" fill="#c60b1e" />
        <rect y="10" width="60" height="20" fill="#ffc400" />
      </>
    ),
  },
]

function SeletorIdioma({ aoEscolher }: Props) {
  const { idioma, textos } = useIdioma()

  return (
    <div className={estilos.seletor} role="group" aria-label={textos.idioma}>
      {OPCOES.map((opcao) => (
        <button
          key={opcao.valor}
          type="button"
          className={estilos.opcao}
          aria-label={opcao.nome}
          aria-pressed={opcao.valor === idioma}
          onClick={() => aoEscolher(opcao.valor)}
        >
          <svg className={estilos.bandeira} viewBox="0 0 60 40" aria-hidden="true">
            {opcao.bandeira}
          </svg>
          {opcao.valor.toUpperCase()}
        </button>
      ))}
    </div>
  )
}

export default SeletorIdioma
