import { useCallback, useEffect, useRef, useState } from 'react'

const NOME = 'som-do-balcao'
const NOTAS = { pedido: [660, 880], chamada: [880, 660, 880] }

export type Aviso = keyof typeof NOTAS

function lerPreferencia(): boolean {
  try {
    return localStorage.getItem(NOME) !== 'desligado'
  } catch {
    return true
  }
}

// O som é feito pelo próprio navegador: não há ficheiro para descarregar.
// Os navegadores só deixam tocar depois de alguém tocar na página, e por isso
// "bloqueado" existe: a tela tem de o dizer, senão parece que está tudo bem.
export function useSom() {
  const [ligado, setLigado] = useState(lerPreferencia)
  const [bloqueado, setBloqueado] = useState(true)
  const audio = useRef<AudioContext | null>(null)

  useEffect(() => {
    const contexto = new AudioContext()
    audio.current = contexto
    const conferir = () => setBloqueado(contexto.state !== 'running')
    const acordar = () => {
      if (contexto.state !== 'running') contexto.resume().catch(console.error)
    }
    contexto.addEventListener('statechange', conferir)
    document.addEventListener('click', acordar)
    acordar()
    return () => {
      contexto.removeEventListener('statechange', conferir)
      document.removeEventListener('click', acordar)
      contexto.close().catch(console.error)
    }
  }, [])

  const tocar = useCallback((aviso: Aviso) => {
    const contexto = audio.current
    if (contexto === null || contexto.state !== 'running') return
    NOTAS[aviso].forEach((frequencia, posicao) => {
      const inicio = contexto.currentTime + posicao * 0.18
      const nota = contexto.createOscillator()
      const volume = contexto.createGain()
      nota.frequency.value = frequencia
      volume.gain.setValueAtTime(0.0001, inicio)
      volume.gain.exponentialRampToValueAtTime(0.4, inicio + 0.02)
      volume.gain.exponentialRampToValueAtTime(0.0001, inicio + 0.5)
      nota.connect(volume).connect(contexto.destination)
      nota.start(inicio)
      nota.stop(inicio + 0.5)
    })
  }, [])

  function alternar() {
    const novo = bloqueado ? true : !ligado
    setLigado(novo)
    // Um toque de exemplo, para se ouvir logo que funciona.
    if (novo) {
      audio.current
        ?.resume()
        .then(() => tocar('pedido'))
        .catch(console.error)
    }
    try {
      localStorage.setItem(NOME, novo ? 'ligado' : 'desligado')
    } catch (erro) {
      console.error(erro)
    }
  }

  return { ligado, bloqueado: ligado && bloqueado, alternar, tocar }
}
