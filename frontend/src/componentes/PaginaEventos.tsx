import type { Evento } from '../api'
import { useIdioma } from '../idioma'
import EventoCompleto from './EventoCompleto'
import Janela from './Janela'
import estilos from './PaginaEventos.module.css'

type Props = {
  eventos: Evento[]
  escolhido: number
  aoFechar: () => void
}

function PaginaEventos({ eventos, escolhido, aoFechar }: Props) {
  const { textos } = useIdioma()
  // O evento em que se tocou vem primeiro; os outros seguem por data.
  const ordenados = [
    ...eventos.filter((evento) => evento.id === escolhido),
    ...eventos.filter((evento) => evento.id !== escolhido),
  ]

  return (
    <Janela idDoTitulo="titulo-pagina-eventos" aoFechar={aoFechar}>
      <div className={estilos.corpo}>
        <h2 id="titulo-pagina-eventos" className={estilos.titulo}>
          {textos.proximosEventos}
        </h2>
        <ul className={estilos.eventos}>
          {ordenados.map((evento) => (
            <EventoCompleto key={evento.id} evento={evento} />
          ))}
        </ul>
      </div>
    </Janela>
  )
}

export default PaginaEventos
