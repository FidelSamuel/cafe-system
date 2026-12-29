import Logotipo from '../componentes/Logotipo'
import Icone, { type NomeDoIcone } from './Icone'
import estilos from './Navegacao.module.css'

export type Tela = 'pedidos' | 'mesas' | 'esgotados'

const SEPARADORES: { tela: Tela; icone: NomeDoIcone; texto: string }[] = [
  { tela: 'pedidos', icone: 'pedido', texto: 'Pedidos' },
  { tela: 'mesas', icone: 'mesa', texto: 'Mesas' },
  { tela: 'esgotados', icone: 'esgotado', texto: 'Esgotados' },
]

type Props = {
  tela: Tela
  avisos: Record<Tela, number>
  som: { ligado: boolean; bloqueado: boolean; alternar: () => void }
  eAdmin: boolean
  aoEscolher: (tela: Tela) => void
  aoSair: () => void
}

function Navegacao({
  tela,
  avisos,
  som,
  eAdmin,
  aoEscolher,
  aoSair,
}: Props) {
  const aTocar = som.ligado && !som.bloqueado

  return (
    <nav className={estilos.navegacao} aria-label="Balcão">
      {eAdmin ? (
        <a
          className={estilos.logotipo}
          href="/painel"
          aria-label="Ir para o painel"
        >
          <Logotipo />
        </a>
      ) : (
        <div className={estilos.logotipo}>
          <Logotipo />
        </div>
      )}
      {SEPARADORES.map((separador) => (
        <button
          key={separador.tela}
          type="button"
          aria-current={separador.tela === tela ? 'page' : undefined}
          onClick={() => aoEscolher(separador.tela)}
        >
          <Icone nome={separador.icone} />
          {separador.texto}
          {avisos[separador.tela] > 0 && (
            <span className={estilos.quantos}>{avisos[separador.tela]}</span>
          )}
        </button>
      ))}
      <button
        type="button"
        className={`${estilos.som} ${som.bloqueado ? estilos.atencao : ''}`}
        onClick={som.alternar}
      >
        <Icone nome={aTocar ? 'som' : 'semSom'} />
        {som.bloqueado ? 'Ativar som' : aTocar ? 'Com som' : 'Sem som'}
      </button>
      {/* Só para poupar um caminho sem saída: quem barra o painel é a API. */}
      {eAdmin && (
        <a href="/painel">
          <Icone nome="painel" />
          Painel
        </a>
      )}
      <button type="button" onClick={aoSair}>
        <Icone nome="sair" />
        Sair
      </button>
    </nav>
  )
}

export default Navegacao
