import type { EstadoDoPedido, ItemCardapio, PedidoDaMesa } from '../api'
import { formatarHora, formatarPreco, numeroDoPedido } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import { multiplicarPreco } from '../pedido'
import type { Chamada } from '../useChamada'
import type { Dados } from '../useDados'
import { useToqueSeguro } from '../useToqueSeguro'
import estilos from './Conta.module.css'

export type Mesa = {
  numero: number
  total: string
  pedidos: PedidoDaMesa[]
}

type Props = {
  dados: Dados<Mesa>
  itens: Map<number, ItemCardapio>
  chamada: Chamada
  aoPedirConta: () => void
  aoVerMenu: () => void
}

function Conta({
  dados,
  itens,
  chamada,
  aoPedirConta,
  aoVerMenu,
}: Props) {
  const { idioma, textos } = useIdioma()
  const seguro = useToqueSeguro('conta')

  const estados: Record<EstadoDoPedido, string> = {
    pending: textos.estadoRecebido,
    preparing: textos.estadoEmPreparacao,
    ready: textos.estadoPronto,
    delivered: textos.estadoEntregue,
  }

  if (dados.fase !== 'pronto') {
    return (
      <p className={estilos.mensagem} role="status">
        {dados.fase === 'erro' ? textos.contaFalhou : textos.aCarregarConta}
      </p>
    )
  }

  const { pedidos, total } = dados.valor
  if (pedidos.length === 0) {
    return (
      <>
        <div className={estilos.vazia}>
          <h3 className={estilos.titulo}>{textos.contaVazia}</h3>
          <p>{textos.contaVaziaAjuda}</p>
        </div>
        <div className={estilos.fundo}>
          <button
            type="button"
            className={estilos.botao}
            onClick={() => seguro(aoVerMenu)}
          >
            {textos.verMenu}
          </button>
        </div>
      </>
    )
  }

  return (
    <>
      <ul className={estilos.pedidos}>
        {pedidos.map((pedido) => (
          <li key={pedido.id} className={estilos.pedido}>
            <div className={estilos.linha}>
              <h3 className={estilos.numero}>
                {textos.pedidoNumero(numeroDoPedido(pedido.order_number))} ·{' '}
                {formatarHora(pedido.created_at, idioma)}
              </h3>
              <span className={estilos.estado} data-estado={pedido.status}>
                {estados[pedido.status]}
              </span>
            </div>
            {pedido.items.map((linha, indice) => {
              const item = itens.get(linha.menu_item_id ?? -1)
              return (
                <div key={indice}>
                  <p className={estilos.linha}>
                    <span>
                      {linha.quantity} ×{' '}
                      {item ? nomeNoIdioma(item, idioma) : linha.name}
                    </span>
                    <span className={estilos.preco}>
                      {formatarPreco(
                        multiplicarPreco(linha.unit_price, linha.quantity),
                        idioma,
                      )}
                    </span>
                  </p>
                  {linha.notes && <p className={estilos.nota}>{linha.notes}</p>}
                </div>
              )
            })}
          </li>
        ))}
      </ul>

      <div className={estilos.fundo}>
        <p className={estilos.total}>
          <span>{textos.totalAPagar}</span>
          <strong>{formatarPreco(total, idioma)}</strong>
        </p>
        {chamada === 'chamado' ? (
          <p className={estilos.chamado} role="status">
            ✓ {textos.jaChamamos}
          </p>
        ) : (
          <button
            type="button"
            className={estilos.botao}
            disabled={chamada === 'a chamar'}
            onClick={() => seguro(aoPedirConta)}
          >
            {textos.pedirConta}
          </button>
        )}
        <p className={estilos.ajuda} role={chamada === 'falhou' ? 'alert' : undefined}>
          {chamada === 'chamado' && textos.levaAConta}
          {chamada === 'falhou' && textos.chamadaFalhou}
          {(chamada === 'parada' || chamada === 'a chamar') &&
            textos.pagamentoNoEmpregado}
        </p>
      </div>
    </>
  )
}

export default Conta
