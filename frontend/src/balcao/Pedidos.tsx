import { useState } from 'react'
import { mudarEstado, type PedidoDoBalcao } from './apiBalcao'
import CartaoPedido from './CartaoPedido'
import { ETAPAS, type Etapa } from './etapas'
import Icone from './Icone'
import type { Tratar } from './useAcoes'
import estilos from './Pedidos.module.css'

type Props = {
  sessao: string
  pedidos: PedidoDoBalcao[]
  agora: number
  aTratar: string[]
  tratar: Tratar
  seguro: (acao: () => void) => void
}

function Pedidos({ sessao, pedidos, agora, aTratar, tratar, seguro }: Props) {
  const [aberta, setAberta] = useState<Etapa['estado']>('pending')
  const colunas = ETAPAS.map((etapa) => ({
    etapa,
    lista: pedidos.filter((pedido) => pedido.status === etapa.estado),
  }))

  return (
    <>
      <div className={estilos.escolher} role="group" aria-label="Etapa">
        {colunas.map(({ etapa, lista }) => (
          <button
            key={etapa.estado}
            type="button"
            data-etapa={etapa.estado}
            aria-pressed={aberta === etapa.estado}
            onClick={() => setAberta(etapa.estado)}
          >
            <span className={estilos.numero}>{lista.length}</span>
            {etapa.titulo}
          </button>
        ))}
      </div>

      <div className={estilos.colunas}>
        {colunas.map(({ etapa, lista }) => (
          <section
            key={etapa.estado}
            className={estilos.coluna}
            data-etapa={etapa.estado}
            data-aberta={aberta === etapa.estado}
            aria-label={etapa.titulo}
          >
            <h2 className={estilos.titulo}>
              <Icone nome={etapa.icone} tamanho={26} />
              {etapa.titulo}
              <span className={estilos.numero}>{lista.length}</span>
            </h2>
            <ul className={estilos.lista}>
              {lista.map((pedido) => {
                const chave = `pedido ${pedido.id}`
                return (
                  <CartaoPedido
                    key={pedido.id}
                    pedido={pedido}
                    etapa={etapa}
                    agora={agora}
                    ocupado={aTratar.includes(chave)}
                    aoAvancar={() =>
                      seguro(() =>
                        tratar(chave, () =>
                          mudarEstado(sessao, pedido.id, etapa.seguinte),
                        ),
                      )
                    }
                  />
                )
              })}
            </ul>
          </section>
        ))}
      </div>
    </>
  )
}

export default Pedidos
