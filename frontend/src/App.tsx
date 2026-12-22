import { useEffect, useState } from 'react'
import { buscarCardapio, type ItemCardapio } from './api'
import estilos from './App.module.css'
import Cabecalho from './componentes/Cabecalho'
import Eventos from './componentes/Eventos'
import Menu from './componentes/Menu'
import { IdiomaContext, LOCALIDADES, TEXTOS, type Idioma } from './idioma'

type Estado =
  | { fase: 'a carregar' }
  | { fase: 'erro' }
  | { fase: 'pronto'; itens: ItemCardapio[] }

function App() {
  const [idioma, setIdioma] = useState<Idioma>('pt')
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

  useEffect(() => {
    document.documentElement.lang = LOCALIDADES[idioma]
  }, [idioma])

  const textos = TEXTOS[idioma]
  const temItens = estado.fase === 'pronto' && estado.itens.length > 0

  return (
    <IdiomaContext value={idioma}>
      <Cabecalho aoEscolherIdioma={setIdioma} />
      <main className={estilos.conteudo}>
        <Eventos />

        {!temItens && <h1>{textos.menu}</h1>}

        {estado.fase === 'a carregar' && (
          <p className={estilos.aviso}>{textos.aCarregar}</p>
        )}

        {estado.fase === 'erro' && (
          <p className={estilos.aviso} role="alert">
            {textos.erro}
          </p>
        )}

        {estado.fase === 'pronto' && estado.itens.length === 0 && (
          <p className={estilos.aviso}>{textos.menuVazio}</p>
        )}

        {temItens && <Menu itens={estado.itens} />}
      </main>
    </IdiomaContext>
  )
}

export default App
