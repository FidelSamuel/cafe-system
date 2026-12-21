import { useEffect, useState } from 'react'
import estilos from './App.module.css'
import Cabecalho from './componentes/Cabecalho'

const API_URL = 'http://localhost:8000'

type Estado = 'a ligar' | 'ligado' | 'erro'

function App() {
  const [estado, setEstado] = useState<Estado>('a ligar')

  useEffect(() => {
    async function verificarApi() {
      try {
        const resposta = await fetch(`${API_URL}/health`)
        setEstado(resposta.ok ? 'ligado' : 'erro')
      } catch {
        setEstado('erro')
      }
    }

    verificarApi()
  }, [])

  return (
    <>
      <Cabecalho />
      <main className={estilos.conteudo}>
        <h1 className={estilos.titulo}>Menu</h1>
        <p className={estilos.estado}>API: {estado}</p>
      </main>
    </>
  )
}

export default App
