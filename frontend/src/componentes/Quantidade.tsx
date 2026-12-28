import { useIdioma } from '../idioma'
import { MAXIMO_POR_ITEM } from '../pedido'
import estilos from './Quantidade.module.css'

type Props = {
  nome: string
  valor: number
  minimo: number
  aoMudar: (valor: number) => void
}

function Quantidade({ nome, valor, minimo, aoMudar }: Props) {
  const { textos } = useIdioma()

  return (
    <div className={estilos.quantidade} role="group" aria-label={nome}>
      <button
        type="button"
        className={estilos.botao}
        aria-label={textos.menosUm}
        disabled={valor <= minimo}
        onClick={() => aoMudar(valor - 1)}
      >
        −
      </button>
      <span className={estilos.valor} aria-live="polite">
        {valor}
      </span>
      <button
        type="button"
        className={estilos.botao}
        aria-label={textos.maisUm}
        disabled={valor >= MAXIMO_POR_ITEM}
        onClick={() => aoMudar(valor + 1)}
      >
        +
      </button>
    </div>
  )
}

export default Quantidade
