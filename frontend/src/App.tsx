import { useEffect, useReducer, useState } from 'react'
import { buscarCardapio, type ItemCardapio } from './api'
import estilos from './App.module.css'
import Cabecalho from './componentes/Cabecalho'
import DetalheItem from './componentes/DetalheItem'
import Eventos from './componentes/Eventos'
import Menu from './componentes/Menu'
import PainelPedido from './componentes/PainelPedido'
import { formatarPreco } from './formatar'
import {
  IdiomaContext,
  LOCALIDADES,
  nomeNoIdioma,
  TEXTOS,
  type Idioma,
} from './idioma'
import { contarItens, mudarPedido, somarPrecos, type Linha } from './pedido'
import { useDados } from './useDados'

const TEMPO_DO_AVISO = 2_500

function App() {
  const [idioma, setIdioma] = useState<Idioma>('pt')
  const [linhas, mudar] = useReducer(mudarPedido, [])
  const [aberto, setAberto] = useState<ItemCardapio | null>(null)
  const [painelAberto, setPainelAberto] = useState(false)
  const [aviso, setAviso] = useState<{ item: ItemCardapio } | null>(null)
  const cardapio = useDados(buscarCardapio)

  useEffect(() => {
    document.documentElement.lang = LOCALIDADES[idioma]
  }, [idioma])

  useEffect(() => {
    if (aviso === null) return
    const relogio = setTimeout(() => setAviso(null), TEMPO_DO_AVISO)
    return () => clearTimeout(relogio)
  }, [aviso])

  function adicionar(item: ItemCardapio) {
    mudar({ tipo: 'somar', item })
    setAviso({ item })
  }

  function guardar(linha: Linha) {
    mudar({ tipo: 'definir', linha })
    setAviso({ item: linha.item })
    setAberto(null)
  }

  const textos = TEXTOS[idioma]
  const textoDoAviso =
    aviso && textos.adicionado(nomeNoIdioma(aviso.item, idioma))
  const temItens = cardapio.fase === 'pronto' && cardapio.valor.length > 0

  return (
    <IdiomaContext value={idioma}>
      <div className={estilos.ecra}>
        <Cabecalho aoEscolherIdioma={setIdioma} />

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

              {cardapio.fase === 'pronto' && cardapio.valor.length === 0 && (
                <p className={estilos.mensagem}>{textos.menuVazio}</p>
              )}

              {temItens && (
                <Menu
                  itens={cardapio.valor}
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
                  <span>
                    {textoDoAviso
                      ? `✓ ${textoDoAviso}`
                      : `${textos.verPedido} · ${textos.itens(contarItens(linhas))}`}
                  </span>
                  <span>{formatarPreco(somarPrecos(linhas), idioma)}</span>
                </button>
              </div>
            )}
          </div>

          {painelAberto && (
            <PainelPedido
              linhas={linhas}
              mudar={mudar}
              aoFechar={() => setPainelAberto(false)}
            />
          )}
        </div>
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
    </IdiomaContext>
  )
}

export default App
