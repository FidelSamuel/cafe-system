import { useCallback, useEffect, useState } from 'react'
import estilos from './App.module.css'
import {
  esquecerCodigo,
  guardarCodigo,
  lerCodigo,
  lerCodigoDaLigacao,
  limparLigacao,
} from './codigoDaMesa'
import Cabecalho from './componentes/Cabecalho'
import AindaAi from './componentes/AindaAi'
import ConfigurarMesa from './componentes/ConfigurarMesa'
import Tablet from './componentes/Tablet'
import { esquecerEnvio } from './envioGuardado'
import { IdiomaContext, LOCALIDADES, type Idioma } from './idioma'
import { useInatividade } from './useInatividade'

function App() {
  const [idioma, setIdioma] = useState<Idioma>('pt')
  // O código que veio de um QR ganha ao que já estava guardado neste tablet.
  const [codigo, setCodigo] = useState(() => lerCodigoDaLigacao() ?? lerCodigo())
  const [cliente, setCliente] = useState(1)

  useEffect(() => {
    document.documentElement.lang = LOCALIDADES[idioma]
  }, [idioma])

  useEffect(() => {
    function receber() {
      const novo = lerCodigoDaLigacao()
      if (novo === null) return
      limparLigacao()
      if (novo !== lerCodigo()) esquecerEnvio()
      guardarCodigo(novo)
      setCodigo(novo)
    }
    receber()
    // Se o tablet já tinha a página aberta, a ligação só muda o fim do endereço.
    window.addEventListener('hashchange', receber)
    return () => window.removeEventListener('hashchange', receber)
  }, [])

  function configurar(novo: string) {
    guardarCodigo(novo)
    setCodigo(novo)
  }

  // Só se perde o código que a API recusou. Uma recusa do código antigo pode chegar
  // atrasada, já depois de se ler um QR novo, e não pode apagar o novo.
  const perderCodigo = useCallback(() => {
    if (lerCodigo() === codigo) {
      esquecerCodigo()
      esquecerEnvio()
    }
    setCodigo((atual) => (atual === codigo ? null : atual))
  }, [codigo])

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
            key={`${cliente} ${codigo}`}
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
