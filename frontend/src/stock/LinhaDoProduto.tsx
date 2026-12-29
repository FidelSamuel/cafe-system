import Icone from '../balcao/Icone'
import Foto from '../componentes/Foto'
import type { Produto } from './apiStock'
import { escreverProntas } from './medidas'
import estilos from './Linhas.module.css'

type Props = {
  produto: Produto
  aoProduzir: () => void
  aoContar: () => void
}

function descrever(quantas: number): string {
  return quantas < 0
    ? `${quantas}: abaixo de zero, conte as que há`
    : escreverProntas(quantas)
}

function LinhaDoProduto({ produto, aoProduzir, aoContar }: Props) {
  const { id, name_pt, image_url, stock_quantity, recipe } = produto
  return (
    <li className={estilos.linha} data-pouco={stock_quantity <= 0}>
      <span className={estilos.foto}>
        <Foto endereco={image_url} nome={name_pt} />
      </span>
      <div className={`${estilos.nome} ${estilos.produto}`}>
        <strong>{name_pt}</strong>
        <span>{descrever(stock_quantity)}</span>
      </div>
      <div className={estilos.botoes}>
        {recipe.length === 0 ? (
          <a className={estilos.principal} href={`#/menu/${id}/receita`}>
            Escrever a receita
          </a>
        ) : (
          <button
            type="button"
            className={estilos.principal}
            aria-label={`Fiz uma fornada de ${name_pt}`}
            onClick={aoProduzir}
          >
            <Icone nome="forno" tamanho={20} />
            Fornada
          </button>
        )}
        <button
          type="button"
          aria-label={`Contar ${name_pt}`}
          onClick={aoContar}
        >
          Contar
        </button>
      </div>
    </li>
  )
}

export default LinhaDoProduto
