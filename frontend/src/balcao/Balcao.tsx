import { useCallback, useEffect, useState } from 'react'
import { sair } from './apiBalcao'
import Entrar from './Entrar'
import PainelBalcao from './PainelBalcao'
import { esquecerSessao, guardarSessao, lerSessao } from './sessao'

function Balcao() {
  const [sessao, setSessao] = useState(lerSessao)
  const [terminou, setTerminou] = useState(false)

  useEffect(() => {
    document.title = 'Balcão · Cantinho Gourmet da Silvana'
  }, [])

  function aoEntrar(nova: string) {
    guardarSessao(nova)
    setTerminou(false)
    setSessao(nova)
  }

  const perderSessao = useCallback(() => {
    esquecerSessao()
    setTerminou(true)
    setSessao(null)
  }, [])

  function aoSair(atual: string) {
    // Sai deste aparelho já; avisar a API apaga a sessão também no servidor.
    sair(atual).catch(console.error)
    esquecerSessao()
    setSessao(null)
  }

  if (sessao === null) {
    return <Entrar terminou={terminou} aoEntrar={aoEntrar} />
  }
  return (
    <PainelBalcao
      sessao={sessao}
      aoPerderSessao={perderSessao}
      aoSair={() => aoSair(sessao)}
    />
  )
}

export default Balcao
