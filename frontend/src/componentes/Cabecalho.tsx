import { useIdioma, type Idioma } from '../idioma'
import SeletorIdioma from './SeletorIdioma'
import estilos from './Cabecalho.module.css'

type Props = {
  mesa: number | null
  aoEscolherIdioma: (idioma: Idioma) => void
}

function Cabecalho({ mesa, aoEscolherIdioma }: Props) {
  const { textos } = useIdioma()

  return (
    <header className={estilos.cabecalho}>
      <svg className={estilos.logotipo} viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r="48" className={estilos.disco} />
        <circle cx="50" cy="50" r="43" className={estilos.anel} />
        <text x="50" y="66" textAnchor="middle" className={estilos.letra}>
          S
        </text>
        <circle cx="50" cy="21" r="2.6" className={estilos.ponto} />
      </svg>
      <div>
        <p className={estilos.nome}>Cantinho Gourmet da Silvana</p>
        <p className={estilos.lema}>{textos.lema}</p>
      </div>
      <div className={estilos.direita}>
        {mesa !== null && <p className={estilos.mesa}>{textos.mesa(mesa)}</p>}
        <SeletorIdioma aoEscolher={aoEscolherIdioma} />
      </div>
    </header>
  )
}

export default Cabecalho
