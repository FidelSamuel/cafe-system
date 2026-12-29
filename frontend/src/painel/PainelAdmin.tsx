import { useCallback, useEffect, useState } from 'react'
import Icone from '../balcao/Icone'
import { useAcoes } from '../balcao/useAcoes'
import Logotipo from '../componentes/Logotipo'
import { reporItem, retirarItem, type ItemDoPainel } from './apiPainel'
import EditarItem from './EditarItem'
import ListaDoMenu from './ListaDoMenu'
import { irPara, useCaminho } from './useCaminho'
import estilos from './PainelAdmin.module.css'

type Props = {
  sessao: string
  aoPerderSessao: () => void
  aoSair: () => void
}

const TEMPO_DO_AVISO = 10_000

type Aviso = { texto: string; retirado?: ItemDoPainel }

function PainelAdmin({ sessao, aoPerderSessao, aoSair }: Props) {
  const [aviso, setAviso] = useState<Aviso | null>(null)
  const [versao, setVersao] = useState(0)
  const mudou = useCallback(() => setVersao((v) => v + 1), [])
  const acoes = useAcoes(mudou, aoPerderSessao)
  const { problema, tratar, esquecerProblema } = acoes
  const caminho = useCaminho(esquecerProblema)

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
      <nav className={estilos.navegacao} aria-label="Painel">
        <div className={estilos.logotipo}>
          <Logotipo />
        </div>
        <a href="#/menu" aria-current="page">
          <Icone nome="garfo" />
          Menu
        </a>
        <a href="/balcao" className={estilos.balcao}>
          <Icone nome="pedido" />
          Balcão
        </a>
        <button type="button" onClick={aoSair}>
          <Icone nome="sair" />
          Sair
        </button>
      </nav>
      <main className={estilos.conteudo}>
        {problema && (
          <p className={estilos.problema} role="alert">
            {problema}
          </p>
        )}
        {aviso !== null && caminho.tela === 'lista' && (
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
        {caminho.tela === 'lista' ? (
          <ListaDoMenu {...comum} versao={versao} aoRepor={repor} />
        ) : (
          <EditarItem
            key={caminho.id ?? 'novo'}
            {...comum}
            id={caminho.id}
            aoGuardar={(nome) => {
              setAviso({ texto: `${nome} ficou guardado.` })
              irPara('')
            }}
            aoRetirar={retirar}
          />
        )}
      </main>
    </div>
  )
}

export default PainelAdmin
