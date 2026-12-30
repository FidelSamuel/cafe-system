import { useCallback, useEffect, useRef, useState } from 'react'
import Icone from '../balcao/Icone'
import { useAcoes } from '../balcao/useAcoes'
import { reporItem, retirarItem, type ItemDoPainel } from './apiPainel'
import AvisoTraducao from './AvisoTraducao'
import Categorias from './Categorias'
import EditarItem from './EditarItem'
import ListaDoMenu from './ListaDoMenu'
import Navegacao, { type Area } from './Navegacao'
import Definicoes from '../definicoes/Definicoes'
import EditarEvento from '../eventos/EditarEvento'
import ListaDeEventos from '../eventos/ListaDeEventos'
import Financas from '../financas/Financas'
import Receita from '../stock/Receita'
import Stock from '../stock/Stock'
import { buscarEstadoDaTraducao, traduzirAgora } from './traducao'
import { useDadosComSessao } from './useDadosComSessao'
import {
  irPara,
  irParaEventos,
  useCaminho,
  type Caminho,
} from './useCaminho'
import estilos from './PainelAdmin.module.css'

type Props = {
  sessao: string
  aoPerderSessao: () => void
  aoSair: () => void
}

const TEMPO_DO_AVISO = 10_000
// O que a tradução costuma demorar, depois de se guardar.
const TEMPO_DA_TRADUCAO = 4_000
const COM_TRADUCAO: Caminho['tela'][] = ['lista', 'categorias', 'eventos']

// As telas que não são do Menu.
const AREAS: Partial<Record<Caminho['tela'], Area>> = {
  eventos: 'eventos',
  evento: 'eventos',
  stock: 'stock',
  financas: 'financas',
  definicoes: 'definicoes',
}

const COM_AVISO: Caminho['tela'][] = [
  'lista',
  'eventos',
  'stock',
  'financas',
  'definicoes',
]

type Aviso = { texto: string; retirado?: ItemDoPainel }

function PainelAdmin({ sessao, aoPerderSessao, aoSair }: Props) {
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const [versao, setVersao] = useState(0)
  const [recente, setRecente] = useState(false)
  const relogioDaTraducao = useRef<number | undefined>(undefined)
  // Vai buscar tudo já, e outra vez quando as traduções devem ter chegado.
  const mudou = useCallback(() => {
    setVersao((v) => v + 1)
    setRecente(true)
    clearTimeout(relogioDaTraducao.current)
    relogioDaTraducao.current = window.setTimeout(() => {
      setVersao((v) => v + 1)
      setRecente(false)
    }, TEMPO_DA_TRADUCAO)
  }, [])
  useEffect(() => () => clearTimeout(relogioDaTraducao.current), [])
  const acoes = useAcoes(mudou, aoPerderSessao)
  const { problema, tratar, esquecerProblema } = acoes
  const caminho = useCaminho(esquecerProblema)

  const buscarTraducao = useCallback(
    () => buscarEstadoDaTraducao(sessao),
    [sessao],
  )
  const traducao = useDadosComSessao(buscarTraducao, aoPerderSessao, versao)
  const estadoDaTraducao =
    traducao.dados.fase === 'pronto'
      ? traducao.dados.valor
      : { enabled: false, missing: 0 }

  useEffect(() => {
    if (aviso === null) return
    const relogio = setTimeout(() => setAviso(null), TEMPO_DO_AVISO)
    return () => clearTimeout(relogio)
  }, [aviso])

  async function retirar(item: ItemDoPainel) {
    const correuBem = await tratar(`item ${item.id}`, () =>
      retirarItem(sessao, item.id),
    )
    if (!correuBem) return
    setAviso({ texto: `${item.name_pt} saiu do menu.`, retirado: item })
    irPara('')
  }

  async function repor(item: ItemDoPainel) {
    const correuBem = await tratar(`item ${item.id}`, () =>
      reporItem(sessao, item.id),
    )
    if (correuBem) setAviso({ texto: `${item.name_pt} voltou ao menu.` })
  }

  const comum = { sessao, acoes, aoPerderSessao }

  return (
    <div className={estilos.painel}>
      <Navegacao
        area={AREAS[caminho.tela] ?? 'menu'}
        aoSair={aoSair}
      />
      <main className={estilos.conteudo}>
        {problema && (
          <p className={estilos.problema} role="alert">
            {problema}
          </p>
        )}
        {aviso !== null && COM_AVISO.includes(caminho.tela) && (
          <div className={estilos.aviso} role="status">
            <Icone nome="certo" />
            <p>{aviso.texto}</p>
            {aviso.retirado && (
              <button
                type="button"
                onClick={() => aviso.retirado && repor(aviso.retirado)}
              >
                Repor
              </button>
            )}
            <button
              type="button"
              aria-label="Fechar o aviso"
              onClick={() => setAviso(null)}
            >
              <Icone nome="fechar" />
            </button>
          </div>
        )}
        {COM_TRADUCAO.includes(caminho.tela) && (
          <AvisoTraducao
            estado={estadoDaTraducao}
            recente={recente}
            ocupado={acoes.aTratar.includes('traducao')}
            aoTraduzir={() => tratar('traducao', () => traduzirAgora(sessao))}
          />
        )}
        {caminho.tela === 'lista' && (
          <ListaDoMenu {...comum} versao={versao} aoRepor={repor} />
        )}
        {caminho.tela === 'categorias' && (
          <Categorias
            {...comum}
            versao={versao}
            traduz={estadoDaTraducao.enabled}
          />
        )}
        {caminho.tela === 'item' && (
          <EditarItem
            key={caminho.id ?? 'novo'}
            {...comum}
            id={caminho.id}
            traduz={estadoDaTraducao.enabled}
            aoGuardar={(item) => {
              setAviso({ texto: `${item.name_pt} ficou guardado.` })
              // Sem receita ficava escondido dos clientes: é o passo seguinte.
              irPara(item.missing_recipe ? `${item.id}/receita` : '')
            }}
            aoRetirar={retirar}
          />
        )}
        {caminho.tela === 'receita' && (
          <Receita
            key={caminho.id}
            {...comum}
            id={caminho.id}
            versao={versao}
            aoGuardar={(nome) => {
              setAviso({ texto: `A receita de ${nome} ficou guardada.` })
              irPara('')
            }}
          />
        )}
        {caminho.tela === 'eventos' && (
          <ListaDeEventos
            sessao={sessao}
            versao={versao}
            aoPerderSessao={aoPerderSessao}
          />
        )}
        {caminho.tela === 'evento' && (
          <EditarEvento
            key={`${caminho.id} ${caminho.copiar}`}
            {...comum}
            id={caminho.id}
            copiar={caminho.copiar}
            traduz={estadoDaTraducao.enabled}
            aoAcabar={(texto) => {
              setAviso({ texto })
              irParaEventos()
            }}
          />
        )}
        {caminho.tela === 'financas' && (
          <Financas
            {...comum}
            versao={versao}
            aoAvisar={(texto) => setAviso({ texto })}
          />
        )}
        {caminho.tela === 'definicoes' && (
          <Definicoes
            {...comum}
            versao={versao}
            aoAvisar={(texto) => setAviso({ texto })}
          />
        )}
        {caminho.tela === 'stock' && (
          <Stock
            {...comum}
            versao={versao}
            aoAvisar={(texto) => setAviso({ texto })}
          />
        )}
      </main>
    </div>
  )
}

export default PainelAdmin
