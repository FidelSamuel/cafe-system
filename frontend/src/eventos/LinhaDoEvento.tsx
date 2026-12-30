import Icone, { type NomeDoIcone } from '../balcao/Icone'
import { formatarDiaDaSemana } from '../formatar'
import type { EventoDoPainel } from './apiEventos'
import { verEstado, type EstadoDoEvento } from './datas'
import { listarFaltas } from './textos'
import estilos from './LinhaDoEvento.module.css'

const ICONES: Record<EstadoDoEvento['tipo'], NomeDoIcone> = {
  'nos tablets': 'tablet',
  'mais tarde': 'calendario',
  rascunho: 'alerta',
  passou: 'relogio',
}

const MES = new Intl.DateTimeFormat('pt-PT', {
  month: 'short',
  timeZone: 'UTC',
})

function LinhaDoEvento({ evento }: { evento: EventoDoPainel }) {
  const { id, title_pt, event_date, event_time } = evento
  const estado = verEstado(evento)
  const faltas = estado.tipo === 'passou' ? [] : listarFaltas(evento)
  const ano = event_date.slice(0, 4)
  const doAnoAtual = ano === String(new Date().getFullYear())

  return (
    <li className={estilos.linha} data-estado={estado.tipo}>
      <span className={estilos.data}>
        <strong>{Number(event_date.slice(8))}</strong>
        {MES.format(new Date(event_date)).replace('.', '')}
      </span>
      <div className={estilos.nome}>
        <strong>{title_pt}</strong>
        <span>
          {formatarDiaDaSemana(event_date, 'pt')}
          {event_time !== null && `, ${event_time.slice(0, 5)}`}
          {!doAnoAtual && ` · ${ano}`}
        </span>
      </div>
      <div className={estilos.etiquetas}>
        {faltas.length > 0 && (
          <span className={estilos.falta}>
            <Icone nome="alerta" tamanho={16} />
            Falta {faltas.join(', ')}
          </span>
        )}
        <span className={estilos.estado}>
          <Icone nome={ICONES[estado.tipo]} tamanho={17} />
          {estado.texto}
        </span>
      </div>
      <div className={estilos.botoes}>
        <a href={`#/eventos/${id}/copiar`} aria-label={`Copiar ${title_pt}`}>
          <Icone nome="copiar" tamanho={20} />
          Copiar
        </a>
        <a
          className={estilos.editar}
          href={`#/eventos/${id}`}
          aria-label={`Editar ${title_pt}`}
        >
          Editar
        </a>
      </div>
    </li>
  )
}

export default LinhaDoEvento
