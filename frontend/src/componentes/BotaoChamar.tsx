import { useIdioma } from '../idioma'
import type { Chamada } from '../useChamada'
import estilos from './BotaoChamar.module.css'

type Props = {
  chamada: Chamada
  aoChamar: () => void
}

function BotaoChamar({ chamada, aoChamar }: Props) {
  const { textos } = useIdioma()
  const texto = {
    parada: textos.chamarEmpregado,
    'a chamar': textos.aChamar,
    chamado: `✓ ${textos.empregadoChamado}`,
    falhou: textos.chamadaFalhou,
  }[chamada]

  return (
    <button
      type="button"
      className={estilos.botao}
      disabled={chamada === 'a chamar' || chamada === 'chamado'}
      onClick={aoChamar}
    >
      <span aria-live="polite">{texto}</span>
    </button>
  )
}

export default BotaoChamar
