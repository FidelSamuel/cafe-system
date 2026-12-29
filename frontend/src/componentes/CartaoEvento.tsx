import { useState } from 'react'
import { enderecoDaFoto, type Evento } from '../api'
import { formatarDiaDaSemana, formatarQuando } from '../formatar'
import { useIdioma } from '../idioma'
import estilos from './CartaoEvento.module.css'

type Props = {
  evento: Evento
  aoAbrir: () => void
}

function CartaoEvento({ evento, aoAbrir }: Props) {
  const { idioma } = useIdioma()
  const [fotoFalhou, setFotoFalhou] = useState(false)
  const titulo = evento[`title_${idioma}`] || evento.title_pt
  const descricao = evento[`description_${idioma}`] || evento.description_pt

  return (
    <li className={estilos.cartao}>
      <div className={estilos.texto}>
        <p className={estilos.quando}>
          {formatarQuando(evento.event_date, evento.event_time, idioma)}
        </p>
        <h3 className={estilos.titulo}>
          <button type="button" className={estilos.abrir} onClick={aoAbrir}>
            {titulo}
          </button>
        </h3>
        <p className={estilos.descricao}>
          {descricao || formatarDiaDaSemana(evento.event_date, idioma)}
        </p>
      </div>
      {evento.image_url !== null && !fotoFalhou && (
        <div className={estilos.moldura}>
          <img
            className={estilos.foto}
            src={enderecoDaFoto(evento.image_url)}
            alt=""
            onError={() => setFotoFalhou(true)}
          />
        </div>
      )}
    </li>
  )
}

export default CartaoEvento
