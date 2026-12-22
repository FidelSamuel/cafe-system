import { useState } from 'react'
import type { Evento } from '../api'
import { formatarDiaDaSemana, formatarQuando } from '../formatar'
import estilos from './CartaoEvento.module.css'

type Props = {
  evento: Evento
}

function CartaoEvento({ evento }: Props) {
  const [fotoFalhou, setFotoFalhou] = useState(false)

  return (
    <li className={estilos.cartao}>
      <div className={estilos.texto}>
        <p className={estilos.quando}>
          {formatarQuando(evento.event_date, evento.event_time)}
        </p>
        <h3 className={estilos.titulo}>{evento.title_pt}</h3>
               <p className={estilos.descricao}>
          {evento.description_pt || formatarDiaDaSemana(evento.event_date)}
        </p>
      </div>
      {evento.image_url !== null && !fotoFalhou && (
        <div className={estilos.moldura}>
          <img
            className={estilos.foto}
            src={evento.image_url}
            alt=""
            onError={() => setFotoFalhou(true)}
          />
        </div>
      )}
    </li>
  )
}

export default CartaoEvento