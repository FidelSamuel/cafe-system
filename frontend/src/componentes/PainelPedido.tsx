import type { ReactNode } from 'react'
import { useIdioma } from '../idioma'
import estilos from './PainelPedido.module.css'

export type Aba = 'novo' | 'conta'

type Props = {
  aba: Aba
  porEnviar: number
  porPagar: number
  aoMudarAba: (aba: Aba) => void
  aoFechar: () => void
  children: ReactNode
}

function PainelPedido({
  aba,
  porEnviar,
  porPagar,
  aoMudarAba,
  aoFechar,
  children,
}: Props) {
  const { textos } = useIdioma()

  return (
    <aside className={estilos.painel} aria-label={textos.oSeuPedido}>
      <div className={estilos.topo}>
        <div className={estilos.abas}>
          <button
            type="button"
            className={estilos.aba}
            aria-pressed={aba === 'novo'}
            onClick={() => aoMudarAba('novo')}
          >
            {textos.novoPedido}
            {porEnviar > 0 && ` · ${porEnviar}`}
          </button>
          <button
            type="button"
            className={estilos.aba}
            aria-pressed={aba === 'conta'}
            onClick={() => aoMudarAba('conta')}
          >
            {textos.aConta}{' '}
            {porPagar > 0 && <span className={estilos.marca}>{porPagar}</span>}
          </button>
        </div>
        <button
          type="button"
          className={estilos.fechar}
          aria-label={textos.fechar}
          onClick={aoFechar}
        >
          ×
        </button>
      </div>
      {children}
    </aside>
  )
}

export default PainelPedido
