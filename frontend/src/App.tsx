import { useEffect, useState } from 'react'
import { buscarCardapio, type ItemCardapio } from './api'
import estilos from './App.module.css'
import Cabecalho from './componentes/Cabecalho'
import { formatarPreco } from './formatar'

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

  return (
    <>
      <Cabecalho />
      <main className={estilos.conteudo}>
        <h1 className={estilos.titulo}>Menu</h1>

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

        {estado.fase === 'pronto' && estado.itens.length > 0 && (
          <ul className={estilos.lista}>
            {estado.itens.map((item) => (
              <li key={item.id} className={estilos.linha}>
                <span>{item.name_pt}</span>
                <span>{formatarPreco(item.price)}</span>
              </li>
            ))}
          </ul>
        )}
      </main>
    </>
  )
}

export default App