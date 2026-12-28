import { useCallback, useEffect, useReducer, useState } from 'react'
import {
  buscarCardapio,
  buscarConta,
  ErroDaApi,
  type ItemCardapio,
} from '../api'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma, type Idioma } from '../idioma'
import { contarItens, mudarPedido, somarPrecos, type Linha } from '../pedido'
import { useDados } from '../useDados'
import { useEnvio } from '../useEnvio'
import Cabecalho from './Cabecalho'
import DetalheItem from './DetalheItem'
import Eventos from './Eventos'
import Menu from './Menu'
import PainelPedido from './PainelPedido'
import estilos from './Tablet.module.css'

const TEMPO_DO_AVISO = 2_500

type Props = {
  codigo: string
  aoPerderCodigo: () => void
  aoEscolherIdioma: (idioma: Idioma) => void
}

function Tablet({ codigo, aoPerderCodigo, aoEscolherIdioma }: Props) {
  const { idioma, textos } = useIdioma()
  const [escolhidas, mudar] = useReducer(mudarPedido, [])
  const [aberto, setAberto] = useState<ItemCardapio | null>(null)
  const [painelAberto, setPainelAberto] = useState(false)
  const [aviso, setAviso] = useState<{ item: ItemCardapio } | null>(null)

  const { dados: cardapio, recarregar } = useDados(buscarCardapio)

  const buscarMesa = useCallback(async () => {
    try {
      return await buscarConta(codigo)
    } catch (erro) {
      if (erro instanceof ErroDaApi && erro.estado === 401) aoPerderCodigo()
      throw erro
    }
  }, [codigo, aoPerderCodigo])
  const { dados: conta } = useDados(buscarMesa)

  const { envio, enviar, repetir, acabar } = useEnvio({
    codigo,
    aoPerderCodigo,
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

  function fecharPainel() {
    setPainelAberto(false)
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
        mesa={conta.fase === 'pronto' ? conta.valor.table_number : null}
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

          {!painelAberto && (
            <div className={estilos.barra}>
              <button
                type="button"
                className={estilos.verPedido}
                onClick={() => setPainelAberto(true)}
              >
                <span>{textoDaBarra}</span>
                <span>{formatarPreco(somarPrecos(linhas), idioma)}</span>
              </button>
            </div>
          )}
        </div>

        {painelAberto && (
          <PainelPedido
            linhas={linhas}
            esgotados={esgotados}
            envio={envio}
            mudar={mudar}
            aoEnviar={() => {
              enviar(linhas)
              mudar({ tipo: 'esvaziar' })
            }}
            aoRepetir={repetir}
            aoAcabar={fecharPainel}
            aoFechar={fecharPainel}
          />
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
