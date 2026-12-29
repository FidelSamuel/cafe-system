import { useState } from 'react'
import { ErroDaApi } from '../api'
import { sessaoTerminou } from '../balcao/useBalcao'
import { enviarFoto } from './apiPainel'

const MAXIMO = 10 * 1024 * 1024

// A foto vai logo que é escolhida, e só fica no item quando se carrega em Guardar.
export function useFoto(
  sessao: string,
  aoReceber: (endereco: string) => void,
  aoPerderSessao: () => void,
) {
  const [aEnviar, setAEnviar] = useState(false)
  const [problema, setProblema] = useState<string | null>(null)

  async function enviar(ficheiro: File) {
    // A API também confere. Aqui poupa-se a espera de um envio que ia ser recusado.
    if (ficheiro.size > MAXIMO) {
      setProblema('A foto é grande demais. O máximo são 10 MB.')
      return
    }
    setAEnviar(true)
    setProblema(null)
    try {
      aoReceber(await enviarFoto(sessao, ficheiro))
    } catch (erro) {
      if (sessaoTerminou(erro)) {
        aoPerderSessao()
        return
      }
      console.error(erro)
      setProblema(
        (erro instanceof ErroDaApi && erro.detalhe) ||
          'A foto não chegou. Verifique a ligação e tente outra vez.',
      )
    }
    setAEnviar(false)
  }

  return { aEnviar, problema, enviar }
}
