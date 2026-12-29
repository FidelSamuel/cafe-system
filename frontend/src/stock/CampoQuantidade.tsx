import {
  lerQuantidade,
  nomesDaMedida,
  type Medida,
  type QuantidadeEscrita,
} from './medidas'
import estilos from './Campos.module.css'

type Props = {
  nome: string
  medida: Medida
  valor: QuantidadeEscrita
  aoMudar: (valor: QuantidadeEscrita) => void
}

// Um número e, ao lado, a medida: g ou kg, ml ou L. Quem compra 1 kg escreve 1.
function CampoQuantidade({ nome, medida, valor, aoMudar }: Props) {
  const { pequena, grande } = nomesDaMedida(medida)
  const errada = valor.texto.trim() !== '' && lerQuantidade(valor) === null
  return (
    <div className={estilos.quantidade}>
      <input
        inputMode="decimal"
        aria-label={nome}
        aria-invalid={errada}
        value={valor.texto}
        onChange={(evento) =>
          aoMudar({ ...valor, texto: evento.target.value })
        }
      />
      {grande === null ? (
        <span>{pequena}</span>
      ) : (
        <select
          aria-label={`Medida: ${nome}`}
          value={valor.grande ? 'grande' : 'pequena'}
          onChange={(evento) =>
            aoMudar({ ...valor, grande: evento.target.value === 'grande' })
          }
        >
          <option value="pequena">{pequena}</option>
          <option value="grande">{grande}</option>
        </select>
      )}
      {errada && <p>Escreva assim: 1,5 ou 1500</p>}
    </div>
  )
}

export default CampoQuantidade
