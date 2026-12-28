import type { Evento } from '../api'
import { formatarDiaDaSemana, formatarQuando } from '../formatar'
import { useIdioma } from '../idioma'
import Foto from './Foto'
import Janela from './Janela'
import estilos from './PaginaEventos.module.css'

type Props = {
  eventos: Evento[]
  escolhido: number
  aoFechar: () => void
}

function PaginaEventos({ eventos, escolhido, aoFechar }: Props) {
  const { idioma, textos } = useIdioma()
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
          {ordenados.map((evento) => {
            const nome = evento[`title_${idioma}`] || evento.title_pt
            const descricao =
              evento[`description_${idioma}`] || evento.description_pt
            return (
              <li key={evento.id} className={estilos.evento}>
                {evento.image_url !== null && (
                  <div className={estilos.moldura}>
                    <Foto endereco={evento.image_url} nome={nome} />
                  </div>
                )}
                <div className={estilos.texto}>
                  <p className={estilos.quando}>
                    {formatarDiaDaSemana(evento.event_date, idioma)},{' '}
                    {formatarQuando(
                      evento.event_date,
                      evento.event_time,
                      idioma,
                    )}
                  </p>
                  <h3 className={estilos.nome}>{nome}</h3>
                  {descricao && (
                    <p className={estilos.descricao}>{descricao}</p>
                  )}
                </div>
              </li>
            )
          })}
        </ul>
      </div>
    </Janela>
  )
}

export default PaginaEventos
