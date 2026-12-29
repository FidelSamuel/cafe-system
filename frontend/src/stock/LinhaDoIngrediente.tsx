import Icone from '../balcao/Icone'
import type { Ingrediente } from './apiStock'
import { escreverCusto, escreverQuantidade } from './medidas'
import estilos from './Linhas.module.css'

type Props = {
  ingrediente: Ingrediente
  aoComprar: () => void
  aoContar: () => void
  aoEditar: () => void
}

// A barra cheia são três vezes o mínimo: um terço quer dizer "está na hora".
const CHEIA = 3

function descrever(stock: number, minimo: number, escrito: string): string {
  if (stock < 0) return 'Abaixo de zero: conte o que há'
  if (minimo === 0) return 'Sem mínimo'
  if (stock < minimo) return `Abaixo do mínimo de ${escrito}`
  return stock === minimo ? `Chegou ao mínimo de ${escrito}` : `mínimo ${escrito}`
}

function LinhaDoIngrediente({
  ingrediente,
  aoComprar,
  aoContar,
  aoEditar,
}: Props) {
  const { name, unit, low } = ingrediente
  const stock = Number(ingrediente.stock)
  const minimo = Number(ingrediente.min_stock)
  const custo = Number(ingrediente.cost_per_unit)
  const parte = Math.min(1, Math.max(0, stock / (minimo * CHEIA)))

  return (
    <li className={estilos.linha} data-pouco={low}>
      <div className={estilos.nome}>
        <strong>{name}</strong>
        <span>{custo === 0 ? 'Ainda sem preço' : escreverCusto(custo, unit)}</span>
      </div>
      <div className={estilos.nivel}>
        <p>
          <strong>{escreverQuantidade(stock, unit)}</strong>
          <span>{descrever(stock, minimo, escreverQuantidade(minimo, unit))}</span>
        </p>
        {minimo > 0 && (
          <div className={estilos.barra} aria-hidden="true">
            <span style={{ width: `${parte * 100}%` }} />
          </div>
        )}
      </div>
      <div className={estilos.botoes}>
        <button
          type="button"
          className={estilos.principal}
          aria-label={`Comprei ${name}`}
          onClick={aoComprar}
        >
          <Icone nome="mais" tamanho={20} />
          Comprei
        </button>
        <button
          type="button"
          aria-label={`Contar ${name}`}
          onClick={aoContar}
        >
          Contar
        </button>
        <button
          type="button"
          aria-label={`Editar ${name}`}
          onClick={aoEditar}
        >
          Editar
        </button>
      </div>
    </li>
  )
}

export default LinhaDoIngrediente
