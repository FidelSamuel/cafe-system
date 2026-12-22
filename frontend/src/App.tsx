import { useEffect, useState } from 'react'
import { buscarCardapio, type ItemCardapio } from './api'
import estilos from './App.module.css'
import Cabecalho from './componentes/Cabecalho'
import Eventos from './componentes/Eventos'
import Menu from './componentes/Menu'

type Estado =
  | { fase: 'a carregar' }
  | { fase: 'erro' }
  | { fase: 'pronto'; itens: ItemCardapio[] }

function App() {
  const [estado, setEstado] = useState<Estado>({ fase: 'a carregar' })

  useEffect(() => {
    async function carregar() {
      try {
        const itens = await buscarCardapio()
        setEstado({ fase: 'pronto', itens })
      } catch (erro) {
        console.error(erro)
        setEstado({ fase: 'erro' })
      }
    }

    carregar()
  }, [])

  const temItens = estado.fase === 'pronto' && estado.itens.length > 0

  return (
    <>
      <Cabecalho />
      <main className={estilos.conteudo}>
                <Eventos />
        {!temItens && <h1>Menu</h1>}

        {estado.fase === 'a carregar' && (
          <p className={estilos.aviso}>A carregar o menu…</p>
        )}

        {estado.fase === 'erro' && (
          <p className={estilos.aviso} role="alert">
            Não foi possível carregar o menu. Por favor, chame um empregado.
          </p>
        )}

        {estado.fase === 'pronto' && estado.itens.length === 0 && (
          <p className={estilos.aviso}>O menu está vazio de momento.</p>
        )}

        {temItens && <Menu itens={estado.itens} />}
      </main>
    </>
  )
}

export default App