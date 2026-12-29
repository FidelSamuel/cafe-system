import { useCallback, useEffect } from 'react'
import { buscarConta } from '../balcao/apiBalcao'
import Entrar from '../balcao/Entrar'
import { useSessao } from '../balcao/useSessao'
import PainelAdmin from './PainelAdmin'
import { useDadosComSessao } from './useDadosComSessao'
import estilos from './Painel.module.css'

type PropsDaPorta = {
  sessao: string
  aoPerderSessao: () => void
  aoSair: () => void
}

// Só decide o que mostrar. Quem protege os dados é a API, em cada pedido.
function Porta({ sessao, aoPerderSessao, aoSair }: PropsDaPorta) {
  const buscar = useCallback(() => buscarConta(sessao), [sessao])
  const { dados: conta } = useDadosComSessao(buscar, aoPerderSessao)

  if (conta.fase === 'a carregar') return null
  if (conta.fase === 'erro') {
    return (
      <main className={estilos.aviso}>
        <h1>Sem ligação</h1>
        <p>Não foi possível abrir o painel. Continuamos a tentar.</p>
      </main>
    )
  }
  if (conta.valor.role !== 'admin') {
    return (
      <main className={estilos.aviso}>
        <h1>Esta conta é do balcão</h1>
        <p>
          O painel é só para quem gere o café. Entre com outra conta ou volte
          ao balcão.
        </p>
        <a href="/balcao">Abrir o balcão</a>
        <button type="button" onClick={aoSair}>
          Entrar com outra conta
        </button>
      </main>
    )
  }
  return (
    <PainelAdmin
      sessao={sessao}
      aoPerderSessao={aoPerderSessao}
      aoSair={aoSair}
    />
  )
}

function Painel() {
  const { sessao, terminou, entrar, perder, sair } = useSessao()

  useEffect(() => {
    document.title = 'Painel · Cantinho Gourmet da Silvana'
  }, [])

  if (sessao === null) {
    return <Entrar titulo="Painel" terminou={terminou} aoEntrar={entrar} />
  }
  return <Porta sessao={sessao} aoPerderSessao={perder} aoSair={sair} />
}

export default Painel
