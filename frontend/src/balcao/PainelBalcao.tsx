import { useCallback, useEffect, useState } from 'react'
import { contarProduto } from '../stock/apiStock'
import Contagem from '../stock/Contagem'
import Fornada from '../stock/Fornada'
import { useToqueSeguro } from '../useToqueSeguro'
import { useDados } from '../useDados'
import {
  atenderChamada,
  buscarConta,
  mudarDisponibilidade,
  type Chamada,
  type Disponibilidade,
} from './apiBalcao'
import CartaoChamada from './CartaoChamada'
import Icone from './Icone'
import { montarMesas } from './contas'
import Esgotados from './Esgotados'
import Mesas from './Mesas'
import Navegacao, { type Tela } from './Navegacao'
import Pedidos from './Pedidos'
import PorConfirmar from './PorConfirmar'
import { resumirMesas, resumirPedidos } from './resumos'
import { useAcoes } from './useAcoes'
import { useAvisos } from './useAvisos'
import { useBalcao } from './useBalcao'
import { useItens } from './useItens'
import { useSom, type Aviso } from './useSom'
import estilos from './PainelBalcao.module.css'

type Props = {
  sessao: string
  aoPerderSessao: () => void
  aoSair: () => void
}

const TITULOS = { pedidos: 'Pedidos', mesas: 'Mesas', esgotados: 'Esgotados' }

type Gaveta =
  | { qual: 'fornada'; item: number | null }
  | { qual: 'contagem'; item: Disponibilidade }

const TEMPO_DO_AVISO = 10_000

function PainelBalcao({ sessao, aoPerderSessao, aoSair }: Props) {
  const { situacao, semLigacao, recarregar } = useBalcao(sessao, aoPerderSessao)
  const itens = useItens(sessao, aoPerderSessao)
  const { aTratar, problema, tratar, esquecerProblema } = useAcoes(() => {
    recarregar()
    itens.recarregar()
  }, aoPerderSessao)
  const [tela, setTela] = useState<Tela>('pedidos')
  // A gaveta aberta por cima do balcão. Sem item, a fornada deixa escolher.
  const [gaveta, setGaveta] = useState<Gaveta | null>(null)
  const [aviso, setAviso] = useState<string | null>(null)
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

  useEffect(() => {
    if (aviso === null) return
    const relogio = setTimeout(() => setAviso(null), TEMPO_DO_AVISO)
    return () => clearTimeout(relogio)
  }, [aviso])

  const pedidos = situacao?.pedidos ?? []
  const chamadas = situacao?.chamadas ?? []
  const agora = situacao?.agora ?? 0
  const mesas = montarMesas(situacao?.mesas ?? [], pedidos, chamadas)
  // Nas Mesas, quem quer pagar já aparece com cor própria.
  const naFaixa =
    tela === 'mesas' ? chamadas.filter((c) => c.kind === 'assist') : chamadas

  const porConfirmar =
    itens.dados.fase === 'pronto'
      ? itens.dados.valor.filter(
          (item) =>
            item.available &&
            !item.missing_recipe &&
            item.ready !== null &&
            item.ready <= 0,
        )
      : []

  // Quando um cartão sai, o seguinte sobe para o lugar dele: o segundo toque
  // de um toque duplo não pode mexer no pedido errado.
  const seguro = useToqueSeguro(
    [
      tela,
      ...chamadas.map((chamada) => chamada.id),
      ...pedidos.map((pedido) => `${pedido.id}${pedido.status}`),
      ...porConfirmar.map((item) => `item${item.id}`),
    ].join(' '),
  )

  function irPara(nova: Tela, mesa: number | null = null) {
    esquecerProblema()
    setMesaAberta(mesa)
    setTela(nova)
  }

  function mostrarGaveta(nova: Gaveta | null) {
    esquecerProblema()
    setGaveta(nova)
  }

  async function contar(item: Disponibilidade, contado: number) {
    const correuBem = await tratar('contagem', () =>
      contarProduto(sessao, item.id, contado),
    )
    if (!correuBem) return
    setGaveta(null)
    setAviso(`${item.name_pt}: contagem guardada`)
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
          {tela === 'esgotados' && (
            <button type="button" onClick={() => mostrarGaveta({ qual: 'fornada', item: null })}>
              <Icone nome="forno" />
              Fiz uma fornada
            </button>
          )}
        </header>

        {problema && (
          <p className={estilos.problema} role="alert">
            {problema}
          </p>
        )}

        {aviso && (
          <p className={estilos.aviso} role="status">
            {aviso}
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

        <PorConfirmar
          itens={porConfirmar}
          ocupado={aTratar.includes('acabou')}
          aoContar={(item) => mostrarGaveta({ qual: 'contagem', item })}
          aoProduzir={(item) =>
            mostrarGaveta({ qual: 'fornada', item: item.id })
          }
          aoAcabar={(item) =>
            seguro(() =>
              tratar('acabou', () =>
                mudarDisponibilidade(sessao, item.id, false),
              ),
            )
          }
        />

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
          <Esgotados {...comum} dados={itens.dados} />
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
      {gaveta?.qual === 'contagem' && (
        <Contagem
          nome={gaveta.item.name_pt}
          medida="un"
          atual={gaveta.item.ready ?? 0}
          soInteiros
          ocupado={aTratar.includes('contagem')}
          problema={problema}
          aoContar={(contado) => contar(gaveta.item, contado)}
          aoFechar={() => mostrarGaveta(null)}
        />
      )}
      {gaveta?.qual === 'fornada' && (
        <Fornada
          sessao={sessao}
          inicial={gaveta.item}
          noPainel={false}
          acoes={{ aTratar, problema, tratar }}
          aoPerderSessao={aoPerderSessao}
          aoFechar={() => mostrarGaveta(null)}
          aoRegistar={(texto) => {
            setGaveta(null)
            setAviso(texto)
          }}
        />
      )}
    </div>
  )
}

export default PainelBalcao
