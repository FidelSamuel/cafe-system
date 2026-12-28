import { useState } from 'react'
import type { ItemCardapio } from '../api'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import estilos from './CartaoItem.module.css'

type Props = {
  item: ItemCardapio
}

function CartaoItem({ item }: Props) {
  const { idioma, textos } = useIdioma()
  const nome = nomeNoIdioma(item, idioma)
  const descricao = item[`description_${idioma}`] || item.description_pt
  const alergenios = item.allergens
    .map((alergenio) => nomeNoIdioma(alergenio, idioma))
    .join(', ')
  const [fotoFalhou, setFotoFalhou] = useState(false)
  const temFoto = item.image_url !== null && !fotoFalhou

  return (
    <li className={estilos.cartao}>
      <div className={estilos.moldura}>
        {temFoto ? (
          <img
            className={estilos.foto}
            src={item.image_url ?? undefined}
            alt=""
            loading="lazy"
            onError={() => setFotoFalhou(true)}
          />
        ) : (
          <span className={estilos.inicial} aria-hidden="true">
            {nome.charAt(0)}
          </span>
        )}
      </div>
      <div className={estilos.texto}>
        <h2 className={estilos.nome}>{nome}</h2>
        {descricao && <p className={estilos.descricao}>{descricao}</p>}
        {alergenios && (
          <p className={estilos.alergenios}>
            <strong>{textos.contem}:</strong> {alergenios}
          </p>
        )}
        <p className={estilos.preco}>{formatarPreco(item.price, idioma)}</p>
      </div>
    </li>
  )
}

export default CartaoItem
