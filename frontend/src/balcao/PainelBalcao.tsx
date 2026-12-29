import { useCallback, useState } from 'react'
import { useToqueSeguro } from '../useToqueSeguro'
import { useDados } from '../useDados'
import { atenderChamada, buscarConta, type Chamada } from './apiBalcao'
import CartaoChamada from './CartaoChamada'
import { montarMesas } from './contas'
import Esgotados from './Esgotados'
import Mesas from './Mesas'
import Navegacao, { type Tela } from './Navegacao'
import Pedidos from './Pedidos'
import { resumirMesas, resumirPedidos } from './resumos'
import { useAcoes } from './useAcoes'
import { useAvisos } from './useAvisos'
import { useBalcao } from './useBalcao'
import { useSom, type Aviso } from './useSom'
import estilos from './PainelBalcao.module.css'

type Props = {
  sessao: string
  aoPerderSessao: () => void
  aoSair: () => void
}

const TITULOS = { pedidos: 'Pedidos', mesas: 'Mesas', esgotados: 'Esgotados' }

function PainelBalcao({ sessao, aoPerderSessao, aoSair }: Props) {
  const { situacao, semLigacao, recarregar } = useBalcao(sessao, aoPerderSessao)
  const { aTratar, problema, tratar, esquecerProblema } = useAcoes(
    recarregar,
    aoPerderSessao,
  )
  const [tela, setTela] = useState<Tela>('pedidos')
  const [mesaAberta, setMesaAberta] = useState<number | null>(null)
  const som = useSom()
  const { dados: conta } = useDados(
    useCallback(() => buscarConta(sessao), [sessao]),
  )
  const { ligado, tocar } = som

  const avisar = useCallback(
    (aviso: Aviso) => {
      if (ligado) tocar(aviso)
    },
    [ligado, tocar],
  )
  useAvisos(situacao, avisar)

  const pedidos = situacao?.pedidos ?? []
  const chamadas = situacao?.chamadas ?? []
  const agora = situacao?.agora ?? 0
  const mesas = montarMesas(situacao?.mesas ?? [], pedidos, chamadas)
  // Nas Mesas, quem quer pagar já aparece com cor própria.
  const naFaixa =
    tela === 'mesas' ? chamadas.filter((c) => c.kind === 'assist') : chamadas

  // Quando um cartão sai, o seguinte sobe para o lugar dele: o segundo toque
  // de um toque duplo não pode mexer no pedido errado.
  const seguro = useToqueSeguro(
    [
      tela,
      ...chamadas.map((chamada) => chamada.id),
      ...pedidos.map((pedido) => `${pedido.id}${pedido.status}`),
    ].join(' '),
  )

  function irPara(nova: Tela, mesa: number | null = null) {
    esquecerProblema()
    setMesaAberta(mesa)
    setTela(nova)
  }

  const atender = (chamada: Chamada) =>
    seguro(() =>
      tratar(`chamada ${chamada.id}`, () => atenderChamada(sessao, chamada.id)),
    )
  const comum = { sessao, agora, aTratar, tratar, seguro }

  return (
    <div className={estilos.painel}>
      <main className={estilos.conteudo}>
        {semLigacao && (
          <p className={estilos.semLigacao} role="alert">
            Sem ligação ao café. O que vê pode estar desatualizado; continuamos
            a tentar.
          </p>
        )}
        <header className={estilos.topo}>
          <h1>{TITULOS[tela]}</h1>
          <p>
            {tela === 'esgotados'
              ? 'Acabou alguma coisa? Desligue-a aqui e sai dos tablets.'
              : situacao === null
                ? 'A carregar…'
                : tela === 'pedidos'
                  ? resumirPedidos(pedidos)
                  : resumirMesas(mesas)}
          </p>
        </header>

        {problema && (
          <p className={estilos.problema} role="alert">
            {problema}
          </p>
        )}

        {naFaixa.length > 0 && (
          <section className={estilos.chamadas} aria-label="Mesas a chamar">
            {naFaixa.map((chamada) => (
              <CartaoChamada
                key={chamada.id}
                chamada={chamada}
                agora={agora}
                ocupado={aTratar.includes(`chamada ${chamada.id}`)}
                aoAtender={() => atender(chamada)}
                aoAbrirConta={() =>
                  seguro(() => irPara('mesas', chamada.table_number))
                }
              />
            ))}
          </section>
        )}

        {tela === 'pedidos' && <Pedidos {...comum} pedidos={pedidos} />}
        {tela === 'mesas' && (
          <Mesas
            {...comum}
            mesas={mesas}
            aberta={mesaAberta}
            aoAbrir={(mesa) => irPara('mesas', mesa)}
            aoAtender={atender}
            aoVerPedidos={() => irPara('pedidos')}
          />
        )}
        {tela === 'esgotados' && (
          <Esgotados {...comum} aoPerderSessao={aoPerderSessao} />
        )}
      </main>
      <Navegacao
        tela={tela}
        avisos={{
          pedidos: pedidos.filter((p) => p.status !== 'delivered').length,
          mesas: chamadas.filter((c) => c.kind === 'bill').length,
          esgotados: 0,
        }}
        som={som}
        eAdmin={conta.fase === 'pronto' && conta.valor.role === 'admin'}
        aoEscolher={(nova) => irPara(nova)}
        aoSair={aoSair}
      />
    </div>
  )
}

export default PainelBalcao
