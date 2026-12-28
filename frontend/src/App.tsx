import { useCallback, useEffect, useState } from 'react'
import estilos from './App.module.css'
import { esquecerCodigo, guardarCodigo, lerCodigo } from './codigoDaMesa'
import Cabecalho from './componentes/Cabecalho'
import ConfigurarMesa from './componentes/ConfigurarMesa'
import Tablet from './componentes/Tablet'
import { IdiomaContext, LOCALIDADES, type Idioma } from './idioma'

function App() {
  const [idioma, setIdioma] = useState<Idioma>('pt')
  const [codigo, setCodigo] = useState(lerCodigo)

  useEffect(() => {
    document.documentElement.lang = LOCALIDADES[idioma]
  }, [idioma])

  function configurar(novo: string) {
    guardarCodigo(novo)
    setCodigo(novo)
  }

  const perderCodigo = useCallback(() => {
    esquecerCodigo()
    setCodigo(null)
  }, [])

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
            codigo={codigo}
            aoPerderCodigo={perderCodigo}
            aoEscolherIdioma={setIdioma}
          />
        )}
      </div>
    </IdiomaContext>
  )
}

export default App
