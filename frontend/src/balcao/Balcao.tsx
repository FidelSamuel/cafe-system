import { useEffect } from 'react'
import Entrar from './Entrar'
import PainelBalcao from './PainelBalcao'
import { useSessao } from './useSessao'

function Balcao() {
  const { sessao, terminou, entrar, perder, sair } = useSessao()

  useEffect(() => {
    document.title = 'Balcão · Cantinho Gourmet da Silvana'
  }, [])

  if (sessao === null) {
    return <Entrar titulo="Balcão" terminou={terminou} aoEntrar={entrar} />
  }
  return <PainelBalcao sessao={sessao} aoPerderSessao={perder} aoSair={sair} />
}

export default Balcao
