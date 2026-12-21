import { useEffect, useState } from 'react'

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
    <main>
      <h1>Cantinho Gourmet da Silvana</h1>
      <p>API: {estado}</p>
    </main>
  )
}

export default App