import { MINIMO, sugerirPalavraPasse } from './palavraPasse'
import campos from '../stock/Campos.module.css'
import estilos from './Definicoes.module.css'

type Props = {
  para: string
  valor: string
  aoMudar: (valor: string) => void
}

// Fica à vista de propósito: é para a dar a outra pessoa. Não tem "Copiar": quem
// copiava antes de guardar fechava a gaveta e ficava com uma que não servia.
// O botão está no passo seguinte (DadosParaEntrar), quando já está guardada.
function CampoPalavraPasse({ para, valor, aoMudar }: Props) {
  const curta = valor.length < MINIMO
  return (
    <div className={estilos.palavraPasse}>
      <label className={campos.campo}>
        Palavra-passe
        <input
          autoComplete="off"
          autoCapitalize="none"
          spellCheck={false}
          maxLength={128}
          aria-invalid={valor !== '' && curta}
          value={valor}
          onChange={(evento) => aoMudar(evento.target.value)}
        />
      </label>
      {curta && (
        <p className={campos.ajuda}>Precisa de {MINIMO} letras ou mais.</p>
      )}
      <button
        type="button"
        className={estilos.secundario}
        onClick={() => aoMudar(sugerirPalavraPasse())}
      >
        Sugerir outra
      </button>
      <p className={campos.atencao}>
        Ainda não está guardada. Carregue no botão verde e, a seguir, copie-a
        para a dar {para}.
      </p>
    </div>
  )
}

export default CampoPalavraPasse
