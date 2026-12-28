import type { ItemCardapio } from '../api'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import estilos from './CartaoItem.module.css'
import Foto from './Foto'

type Props = {
  item: ItemCardapio
  aoAbrir: (item: ItemCardapio) => void
  aoAdicionar: (item: ItemCardapio) => void
}

function CartaoItem({ item, aoAbrir, aoAdicionar }: Props) {
  const { idioma, textos } = useIdioma()
  const nome = nomeNoIdioma(item, idioma)
  const descricao = item[`description_${idioma}`] || item.description_pt
  const alergenios = item.allergens
    .map((alergenio) => nomeNoIdioma(alergenio, idioma))
    .join(', ')

  return (
    <li className={estilos.cartao}>
      <div className={estilos.moldura}>
        <Foto endereco={item.image_url} nome={nome} />
      </div>
      <div className={estilos.texto}>
        <h2 className={estilos.nome}>
          <button
            type="button"
            className={estilos.abrir}
            onClick={() => aoAbrir(item)}
          >
            {nome}
          </button>
        </h2>
        {descricao && <p className={estilos.descricao}>{descricao}</p>}
        {alergenios && (
          <p className={estilos.alergenios}>
            <strong>{textos.contem}:</strong> {alergenios}
          </p>
        )}
        <div className={estilos.baixo}>
          <p className={estilos.preco}>{formatarPreco(item.price, idioma)}</p>
          <button
            type="button"
            className={estilos.somar}
            aria-label={`${textos.adicionar}: ${nome}`}
            onClick={() => aoAdicionar(item)}
          >
            +
          </button>
        </div>
      </div>
    </li>
  )
}

export default CartaoItem
