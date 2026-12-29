import type { Chamada } from './apiBalcao'
import Icone from './Icone'
import { escreverHaQuanto, MINUTOS_ATE_URGENTE, minutosDesde } from './tempo'
import estilos from './CartaoChamada.module.css'

type Props = {
  chamada: Chamada
  agora: number
  ocupado: boolean
  aoAtender: () => void
  aoAbrirConta: () => void
}

function CartaoChamada({
  chamada,
  agora,
  ocupado,
  aoAtender,
  aoAbrirConta,
}: Props) {
  const querPagar = chamada.kind === 'bill'
  const acao = querPagar ? 'Abrir a conta' : 'Já fui'
  const minutos = minutosDesde(chamada.created_at, agora)

  return (
    <div
      className={estilos.cartao}
      data-urgente={minutos >= MINUTOS_ATE_URGENTE}
    >
      <Icone nome={querPagar ? 'dinheiro' : 'mao'} tamanho={28} />
      <div className={estilos.texto}>
        <p className={estilos.frase}>
          Mesa {chamada.table_number}{' '}
          {querPagar ? 'quer pagar' : 'precisa de ajuda'}
        </p>
        <p className={estilos.quando}>
          {escreverHaQuanto(chamada.created_at, agora)}
        </p>
      </div>
      <button
        type="button"
        aria-label={`${acao}: mesa ${chamada.table_number}`}
        disabled={ocupado}
        onClick={querPagar ? aoAbrirConta : aoAtender}
      >
        {acao}
      </button>
    </div>
  )
}

export default CartaoChamada
