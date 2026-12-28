import { useCallback, useEffect, useState } from 'react'
import estilos from './App.module.css'
import { esquecerCodigo, guardarCodigo, lerCodigo } from './codigoDaMesa'
import Cabecalho from './componentes/Cabecalho'
import AindaAi from './componentes/AindaAi'
import ConfigurarMesa from './componentes/ConfigurarMesa'
import Tablet from './componentes/Tablet'
import { esquecerEnvio } from './envioGuardado'
import { IdiomaContext, LOCALIDADES, type Idioma } from './idioma'
import { useInatividade } from './useInatividade'

function App() {
  const [idioma, setIdioma] = useState<Idioma>('pt')
  const [codigo, setCodigo] = useState(lerCodigo)
  const [cliente, setCliente] = useState(1)

  useEffect(() => {
    document.documentElement.lang = LOCALIDADES[idioma]
  }, [idioma])

  function configurar(novo: string) {
    guardarCodigo(novo)
    setCodigo(novo)
  }

  const perderCodigo = useCallback(() => {
    esquecerCodigo()
    esquecerEnvio()
    setCodigo(null)
  }, [])

  // Mudar a "key" faz o React recomeçar o tablet do zero: pedido, busca e abas.
  const receberProximo = useCallback(() => {
    setIdioma('pt')
    setCliente((anterior) => anterior + 1)
  }, [])
  const aPerguntar = useInatividade(receberProximo)

  return (
    <IdiomaContext value={idioma}>
      <div className={estilos.ecra}>
        {codigo === null ? (
          <>
            <Cabecalho mesa={null} aoEscolherIdioma={setIdioma} />
            <ConfigurarMesa aoConfigurar={configurar} />
          </>
        ) : (
          <Tablet
            key={cliente}
            codigo={codigo}
            aoPerderCodigo={perderCodigo}
            aoEscolherIdioma={setIdioma}
          />
        )}
      </div>
      {aPerguntar && <AindaAi />}
    </IdiomaContext>
  )
}

export default App
