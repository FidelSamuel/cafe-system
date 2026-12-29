import { useCallback, useEffect, useReducer, useState } from 'react'
import {
  buscarCardapio,
  buscarConta,
  buscarPedidos,
  ErroDaApi,
  type ItemCardapio,
} from '../api'
import { lerEnvio } from '../envioGuardado'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma, type Idioma } from '../idioma'
import { contarItens, mudarPedido, somarPrecos, type Linha } from '../pedido'
import { useChamada } from '../useChamada'
import { useDados } from '../useDados'
import { useEnvio } from '../useEnvio'
import { useToqueSeguro } from '../useToqueSeguro'
import BotaoChamar from './BotaoChamar'
import Cabecalho from './Cabecalho'
import Conta, { type Mesa } from './Conta'
import DetalheItem from './DetalheItem'
import EstadoDoEnvio from './EstadoDoEnvio'
import Eventos from './Eventos'
import Menu from './Menu'
import NovoPedido from './NovoPedido'
import PainelPedido, { type Aba } from './PainelPedido'
import estilos from './Tablet.module.css'

const TEMPO_DO_AVISO = 2_500
const ATUALIZAR_CONTA = 15_000
// Curto, para um item esgotado sair depressa da frente do cliente.
const ATUALIZAR_CARDAPIO = 15_000

type Props = {
  codigo: string
  aoPerderCodigo: () => void
  aoEscolherIdioma: (idioma: Idioma) => void
}

function Tablet({ codigo, aoPerderCodigo, aoEscolherIdioma }: Props) {
  const { idioma, textos } = useIdioma()
  const [escolhidas, mudar] = useReducer(mudarPedido, [])
  const [aberto, setAberto] = useState<ItemCardapio | null>(null)
  // Se ficou um envio por confirmar, o tablet abre logo a mostrá-lo.
  const [aba, setAba] = useState<Aba | null>(() =>
    lerEnvio(codigo) ? 'novo' : null,
  )
  const [aviso, setAviso] = useState<{ item: ItemCardapio } | null>(null)

  const { dados: cardapio, recarregar } = useDados(
    buscarCardapio,
    ATUALIZAR_CARDAPIO,
  )

  const buscarMesa = useCallback(async (): Promise<Mesa> => {
    try {
      const [conta, pedidos] = await Promise.all([
        buscarConta(codigo),
        buscarPedidos(codigo),
      ])
      return { numero: conta.table_number, total: conta.total_due, pedidos }
    } catch (erro) {
      if (erro instanceof ErroDaApi && erro.estado === 401) aoPerderCodigo()
      throw erro
    }
  }, [codigo, aoPerderCodigo])
  const { dados: mesa, recarregar: recarregarMesa } = useDados(
    buscarMesa,
    ATUALIZAR_CONTA,
  )

  const ajuda = useChamada(codigo, 'assist', aoPerderCodigo)
  const pedidoDaConta = useChamada(codigo, 'bill', aoPerderCodigo)
  const seguro = useToqueSeguro(String(aba === null))

  const { envio, enviar, repetir, acabar } = useEnvio({
    codigo,
    aoPerderCodigo,
    aoConfirmar: recarregarMesa,
    aoRecusar: (recusadas, recusa) => {
      mudar({ tipo: 'devolver', linhas: recusadas })
      if (recusa === 'esgotado') recarregar()
    },
  })

  useEffect(() => {
    if (aviso === null) return
    const relogio = setTimeout(() => setAviso(null), TEMPO_DO_AVISO)
    return () => clearTimeout(relogio)
  }, [aviso])

  const itens = cardapio.fase === 'pronto' ? cardapio.valor : []
  const porId = new Map(itens.map((item) => [item.id, item]))
  // Usa o preço e o nome mais recentes do menu, não os de quando foi escolhido.
  const linhas = escolhidas.map((linha) => ({
    ...linha,
    item: porId.get(linha.item.id) ?? linha.item,
  }))
  const esgotados = new Set(
    linhas.map((linha) => linha.item.id).filter((id) => !porId.has(id)),
  )

  function adicionar(item: ItemCardapio) {
    if (envio.fase === 'enviado') acabar()
    mudar({ tipo: 'somar', item })
    setAviso({ item })
  }

  function guardar(linha: Linha) {
    if (envio.fase === 'enviado') acabar()
    mudar({ tipo: 'definir', linha })
    setAviso({ item: linha.item })
    setAberto(null)
  }

  function irPara(nova: Aba | null) {
    setAba(nova)
    if (nova === 'conta') recarregarMesa()
    if (envio.fase === 'enviado') acabar()
  }

  const temItens = itens.length > 0
  const textoDoAviso =
    aviso && textos.adicionado(nomeNoIdioma(aviso.item, idioma))
  let textoDaBarra = `${textos.verPedido} · ${textos.itens(contarItens(linhas))}`
  if (textoDoAviso) textoDaBarra = `✓ ${textoDoAviso}`
  if (envio.fase === 'sem ligação') textoDaBarra = textos.aindaNaoConfirmado

  return (
    <>
      <Cabecalho
        mesa={mesa.fase === 'pronto' ? mesa.valor.numero : null}
        aoEscolherIdioma={aoEscolherIdioma}
      />

      <div className={estilos.corpo}>
        <div className={estilos.esquerda}>
          <main className={estilos.conteudo}>
            <Eventos />

            {!temItens && <h1>{textos.menu}</h1>}

            {cardapio.fase === 'a carregar' && (
              <p className={estilos.mensagem}>{textos.aCarregar}</p>
            )}

            {cardapio.fase === 'erro' && (
              <p className={estilos.mensagem} role="alert">
                {textos.erro}
              </p>
            )}

            {cardapio.fase === 'pronto' && !temItens && (
              <p className={estilos.mensagem}>{textos.menuVazio}</p>
            )}

            {temItens && (
              <Menu
                itens={itens}
                aoAbrir={setAberto}
                aoAdicionar={adicionar}
              />
            )}
          </main>

          <p className={estilos.soLeitorDeEcra} role="status">
            {textoDoAviso}
          </p>

          <div className={estilos.barra}>
            <BotaoChamar chamada={ajuda.chamada} aoChamar={ajuda.chamar} />
            {aba === null && (
              <button
                type="button"
                className={estilos.verPedido}
                onClick={() => seguro(() => setAba('novo'))}
              >
                <span>{textoDaBarra}</span>
                <span>{formatarPreco(somarPrecos(linhas), idioma)}</span>
              </button>
            )}
          </div>
        </div>

        {aba !== null && (
          <PainelPedido
            aba={aba}
            porEnviar={contarItens(linhas)}
            porPagar={mesa.fase === 'pronto' ? mesa.valor.pedidos.length : 0}
            aoMudarAba={irPara}
            aoFechar={() => irPara(null)}
          >
            {aba === 'conta' && (
              <Conta
                dados={mesa}
                itens={porId}
                chamada={pedidoDaConta.chamada}
                aoPedirConta={pedidoDaConta.chamar}
                aoVerMenu={() => irPara(null)}
              />
            )}
            {aba === 'novo' && envio.fase !== 'parado' && (
              <EstadoDoEnvio
                envio={envio}
                aoRepetir={repetir}
                aoContinuar={() => irPara(null)}
                aoVerConta={() => irPara('conta')}
              />
            )}
            {aba === 'novo' && envio.fase === 'parado' && (
              <NovoPedido
                linhas={linhas}
                esgotados={esgotados}
                recusa={envio.recusa}
                mudar={mudar}
                aoEnviar={() => {
                  enviar(linhas)
                  mudar({ tipo: 'esvaziar' })
                }}
              />
            )}
          </PainelPedido>
        )}
      </div>

      {aberto && (
        <DetalheItem
          key={aberto.id}
          item={aberto}
          linha={linhas.find((linha) => linha.item.id === aberto.id)}
          aoFechar={() => setAberto(null)}
          aoGuardar={guardar}
        />
      )}
    </>
  )
}

export default Tablet
