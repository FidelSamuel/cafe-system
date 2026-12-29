import { formatarPreco } from '../formatar'
import { receberMesa, type Chamada } from './apiBalcao'
import ContaDaMesa from './ContaDaMesa'
import type { EstadoDaMesa, MesaDoBalcao } from './contas'
import type { Tratar } from './useAcoes'
import estilos from './Mesas.module.css'

const TEXTOS: Record<EstadoDaMesa, string> = {
  livre: 'Livre',
  'quer pagar': 'Quer pagar',
  pending: 'À espera',
  preparing: 'A preparar',
  ready: 'Para levar',
  delivered: 'Tudo entregue',
}

type Props = {
  sessao: string
  mesas: MesaDoBalcao[]
  aberta: number | null
  agora: number
  aTratar: string[]
  tratar: Tratar
  seguro: (acao: () => void) => void
  aoAbrir: (mesa: number | null) => void
  aoAtender: (chamada: Chamada) => void
  aoVerPedidos: () => void
}

function Mesas({
  sessao,
  mesas,
  aberta,
  agora,
  aTratar,
  tratar,
  seguro,
  aoAbrir,
  aoAtender,
  aoVerPedidos,
}: Props) {
  const mesaAberta = mesas.find((mesa) => mesa.numero === aberta)

  return (
    <div className={estilos.tela} data-conta={mesaAberta !== undefined}>
      <ul className={estilos.mesas}>
        {mesas.map((mesa) => (
          <li key={mesa.numero}>
            <button
              type="button"
              className={estilos.mesa}
              data-etapa={mesa.estado}
              aria-pressed={mesa.numero === aberta}
              aria-label={`Mesa ${mesa.numero}: ${TEXTOS[mesa.estado]}`}
              onClick={() =>
                aoAbrir(mesa.numero === aberta ? null : mesa.numero)
              }
            >
              <span className={estilos.numero}>{mesa.numero}</span>
              <span>
                {TEXTOS[mesa.estado]}
                {mesa.pedidos.length > 0 && (
                  <strong>{formatarPreco(mesa.total, 'pt')}</strong>
                )}
              </span>
            </button>
          </li>
        ))}
      </ul>
      {mesaAberta && (
        <ContaDaMesa
          key={mesaAberta.numero}
          mesa={mesaAberta}
          agora={agora}
          ocupado={aTratar.includes(`mesa ${mesaAberta.numero}`)}
          aoReceber={(forma) =>
            tratar(`mesa ${mesaAberta.numero}`, () =>
              receberMesa(sessao, mesaAberta.numero, forma, mesaAberta.total),
            )
          }
          seguro={seguro}
          aoAtender={aoAtender}
          aoVerPedidos={aoVerPedidos}
          aoFechar={() => aoAbrir(null)}
        />
      )}
    </div>
  )
}

export default Mesas
