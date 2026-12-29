import type { PedidoDoBalcao } from './apiBalcao'
import type { Etapa } from './etapas'
import Icone from './Icone'
import { escreverEspera, MINUTOS_ATE_ATRASAR, minutosDesde } from './tempo'
import estilos from './CartaoPedido.module.css'

type Props = {
  pedido: PedidoDoBalcao
  etapa: Etapa
  agora: number
  ocupado: boolean
  aoAvancar: () => void
}

function CartaoPedido({ pedido, etapa, agora, ocupado, aoAvancar }: Props) {
  const minutos = minutosDesde(pedido.created_at, agora)
  const atrasado = minutos >= MINUTOS_ATE_ATRASAR

  return (
    <li className={estilos.cartao}>
      <div className={estilos.topo}>
        <span className={estilos.numero} aria-hidden="true">
          {pedido.table_number}
        </span>
        <h3>Mesa {pedido.table_number}</h3>
        <span className={estilos.espera} data-atrasado={atrasado}>
          <Icone nome="relogio" tamanho={18} />
          {atrasado && 'Atraso '}
          {escreverEspera(minutos)}
        </span>
      </div>
      <ul className={estilos.itens}>
        {pedido.items.map((item, posicao) => (
          <li key={posicao}>
            <strong>{item.quantity}</strong>
            <div>
              {item.name}
              {item.notes && (
                <p className={estilos.nota}>
                  <Icone nome="nota" tamanho={20} />
                  {item.notes}
                </p>
              )}
            </div>
          </li>
        ))}
      </ul>
      {pedido.notes && (
        <p className={estilos.nota}>
          <Icone nome="nota" tamanho={20} />
          {pedido.notes}
        </p>
      )}
      <button
        type="button"
        className={estilos.avancar}
        aria-label={`${etapa.acao}: mesa ${pedido.table_number}`}
        disabled={ocupado}
        onClick={aoAvancar}
      >
        <Icone nome={etapa.iconeDaAcao} />
        {etapa.acao}
      </button>
    </li>
  )
}

export default CartaoPedido
