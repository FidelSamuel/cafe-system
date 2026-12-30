import Icone from '../balcao/Icone'
import type { EstadoDaTraducao } from './traducao'
import estilos from './PainelAdmin.module.css'

type Props = {
  estado: EstadoDaTraducao
  // Acabou de se guardar: a API ainda está a traduzir.
  recente: boolean
  ocupado: boolean
  aoTraduzir: () => void
}

function AvisoTraducao({ estado, recente, ocupado, aoTraduzir }: Props) {
  if (!estado.enabled || estado.missing === 0) return null
  const textos =
    estado.missing === 1 ? '1 texto' : `${estado.missing} textos`

  if (recente || ocupado) {
    return (
      <p className={estilos.traducao} role="status">
        A traduzir para inglês e espanhol…
      </p>
    )
  }
  return (
    <div className={estilos.traducao}>
      <Icone nome="alerta" tamanho={20} />
      <p>Falta traduzir {textos}. Até lá, aparecem em português.</p>
      <button type="button" onClick={aoTraduzir}>
        Traduzir agora
      </button>
    </div>
  )
}

export default AvisoTraducao
