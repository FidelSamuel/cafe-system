import type { Evento } from '../api'
import { formatarDiaDaSemana, formatarQuando } from '../formatar'
import { useIdioma } from '../idioma'
import Foto from './Foto'
import estilos from './PaginaEventos.module.css'

// O evento como o cliente o vê ao abrir. O painel usa-o para pré-visualizar.
function EventoCompleto({ evento }: { evento: Omit<Evento, 'id'> }) {
  const { idioma } = useIdioma()
  const nome = evento[`title_${idioma}`] || evento.title_pt
  const descricao = evento[`description_${idioma}`] || evento.description_pt

  return (
    <li className={estilos.evento}>
      {evento.image_url !== null && (
        <div className={estilos.moldura}>
          <Foto endereco={evento.image_url} nome={nome} />
        </div>
      )}
      <div className={estilos.texto}>
        <p className={estilos.quando}>
          {formatarDiaDaSemana(evento.event_date, idioma)},{' '}
          {formatarQuando(evento.event_date, evento.event_time, idioma)}
        </p>
        <h3 className={estilos.nome}>{nome}</h3>
        {descricao && <p className={estilos.descricao}>{descricao}</p>}
      </div>
    </li>
  )
}

export default EventoCompleto
