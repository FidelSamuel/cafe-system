import { useEffect, useRef } from 'react'
import Icone, { type NomeDoIcone } from '../balcao/Icone'
import Logotipo from '../componentes/Logotipo'
import estilos from './Navegacao.module.css'

export type Area = 'menu' | 'eventos' | 'stock' | 'financas' | 'definicoes'

type Props = { area: Area; aoSair: () => void }

const SECCOES: { chave: Area; nome: string; icone: NomeDoIcone }[] = [
  { chave: 'menu', nome: 'Menu', icone: 'garfo' },
  { chave: 'eventos', nome: 'Eventos', icone: 'calendario' },
  { chave: 'stock', nome: 'Stock', icone: 'caixa' },
  { chave: 'financas', nome: 'Finanças', icone: 'euro' },
  { chave: 'definicoes', nome: 'Definições', icone: 'definicoes' },
]

// A mesma largura que no CSS: a partir daqui o menu cabe sempre ao lado.
const LARGO = '(min-width: 1024px)'

function Ligacoes({ area, aoSair }: Props) {
  return (
    <>
      {SECCOES.map(({ chave, nome, icone }) => (
        <a
          key={chave}
          href={`#/${chave}`}
          aria-current={area === chave ? 'page' : undefined}
        >
          <Icone nome={icone} />
          {nome}
        </a>
      ))}
      <a href="/balcao" className={estilos.balcao}>
        <Icone nome="pedido" />
        Balcão
      </a>
      <button type="button" onClick={aoSair}>
        <Icone nome="sair" />
        Sair
      </button>
    </>
  )
}

// Numa janela larga, o menu está sempre à vista. Numa estreita, fica atrás do ☰
// e desliza por cima da página.
function Navegacao({ area, aoSair }: Props) {
  const gaveta = useRef<HTMLDialogElement>(null)
  const fechar = () => gaveta.current?.close()

  useEffect(() => {
    // Se a janela alargar com a gaveta aberta, esta deixa de fazer sentido.
    const largo = window.matchMedia(LARGO)
    largo.addEventListener('change', fechar)
    return () => largo.removeEventListener('change', fechar)
  }, [])

  return (
    <>
      <nav className={estilos.lado} aria-label="Painel">
        <a
          className={estilos.logotipo}
          href="#/menu"
          aria-label="Início do painel"
        >
          <Logotipo />
        </a>
        <Ligacoes area={area} aoSair={aoSair} />
      </nav>

      <header className={estilos.barra}>
        <a href="#/menu" aria-label="Início do painel">
          <Logotipo />
        </a>
        <p>Painel</p>
        <button
          type="button"
          aria-label="Abrir o menu"
          aria-haspopup="dialog"
          onClick={() => gaveta.current?.showModal()}
        >
          <Icone nome="menu" tamanho={26} />
        </button>
      </header>

      {/* Tocar no fundo escuro conta como tocar no próprio dialog. Tocar numa
          ligação também fecha: a página nova fica logo à vista. */}
      <dialog
        ref={gaveta}
        className={estilos.gaveta}
        aria-label="Menu do painel"
        onClick={(evento) => {
          const alvo = evento.target as Element
          if (alvo === gaveta.current || alvo.closest('a')) fechar()
        }}
      >
        <nav aria-label="Painel">
          <div className={estilos.topo}>
            <Logotipo />
            <p>Painel</p>
            <button type="button" aria-label="Fechar o menu" onClick={fechar}>
              <Icone nome="fechar" />
            </button>
          </div>
          <Ligacoes area={area} aoSair={aoSair} />
        </nav>
      </dialog>
    </>
  )
}

export default Navegacao
