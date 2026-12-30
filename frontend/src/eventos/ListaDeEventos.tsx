import { useCallback, useState } from 'react'
import Icone from '../balcao/Icone'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import { buscarTodosOsEventos, type EventoDoPainel } from './apiEventos'
import { diasAte, verEstado } from './datas'
import LinhaDoEvento from './LinhaDoEvento'
import lista from '../painel/ListaDoMenu.module.css'

type Props = {
  sessao: string
  versao: number
  aoPerderSessao: () => void
}

function resumir(aSeguir: EventoDoPainel[]): string {
  if (aSeguir.length === 0) return 'Nada marcado'
  const visiveis = aSeguir.filter(
    (evento) => verEstado(evento).tipo === 'nos tablets',
  ).length
  return `${aSeguir.length} a seguir, ${visiveis} nos tablets`
}

function ListaDeEventos({ sessao, versao, aoPerderSessao }: Props) {
  const [passados, setPassados] = useState(false)
  const buscar = useCallback(() => buscarTodosOsEventos(sessao), [sessao])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao, versao)

  const eventos = dados.fase === 'pronto' ? dados.valor : []
  const aSeguir = eventos.filter(({ event_date }) => diasAte(event_date) >= 0)
  // Dos que já passaram, o mais recente vem primeiro.
  const visiveis = passados
    ? eventos.filter(({ event_date }) => diasAte(event_date) < 0).reverse()
    : aSeguir

  return (
    <>
      <header className={lista.topo}>
        <h1>Eventos</h1>
        {dados.fase === 'pronto' && <p>{resumir(aSeguir)}</p>}
        <a
          className={lista.novo}
          style={{ marginLeft: 'auto' }}
          href="#/eventos/novo"
        >
          <Icone nome="mais" />
          Novo evento
        </a>
      </header>

      <div className={lista.filtros}>
        <button
          type="button"
          aria-pressed={!passados}
          onClick={() => setPassados(false)}
        >
          A seguir
        </button>
        <button
          type="button"
          aria-pressed={passados}
          onClick={() => setPassados(true)}
        >
          Já passaram
        </button>
      </div>

      {dados.fase !== 'pronto' && (
        <p>
          {dados.fase === 'erro'
            ? 'Não foi possível mostrar os eventos. Continuamos a tentar.'
            : 'A carregar os eventos…'}
        </p>
      )}
      {dados.fase === 'pronto' && visiveis.length === 0 && (
        <p className={lista.vazio}>
          {passados
            ? 'Ainda nenhum evento passou.'
            : 'Não há eventos marcados. Nos tablets, essa parte fica escondida.'}
        </p>
      )}
      {visiveis.length > 0 && (
        <ul className={lista.itens}>
          {visiveis.map((evento) => (
            <LinhaDoEvento key={evento.id} evento={evento} />
          ))}
          {!passados && (
            <li className={lista.vazio}>
              Os tablets mostram os eventos dos próximos 30 dias.
            </li>
          )}
        </ul>
      )}
    </>
  )
}

export default ListaDeEventos
