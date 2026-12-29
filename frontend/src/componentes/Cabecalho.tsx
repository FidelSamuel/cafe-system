import { useIdioma, type Idioma } from '../idioma'
import Logotipo from './Logotipo'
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
      <Logotipo />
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
