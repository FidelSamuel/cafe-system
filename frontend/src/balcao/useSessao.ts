import { useCallback, useState } from 'react'
import { sair as sairDaApi } from './apiBalcao'
import { esquecerSessao, guardarSessao, lerSessao } from './sessao'

// A mesma sessão serve o balcão e o painel: quem manda no acesso é a API.
export function useSessao() {
  const [sessao, setSessao] = useState(lerSessao)
  const [terminou, setTerminou] = useState(false)

  function entrar(nova: string) {
    guardarSessao(nova)
    setTerminou(false)
    setSessao(nova)
  }

  const perder = useCallback(() => {
    esquecerSessao()
    setTerminou(true)
    setSessao(null)
  }, [])

  function sair() {
    // Sai deste aparelho já; avisar a API apaga a sessão também no servidor.
    if (sessao !== null) sairDaApi(sessao).catch(console.error)
    esquecerSessao()
    setTerminou(false)
    setSessao(null)
  }

  return { sessao, terminou, entrar, perder, sair }
}
