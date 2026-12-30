import Gaveta from '../stock/Gaveta'
import campos from '../stock/Campos.module.css'
import estilos from './Definicoes.module.css'

type Props = {
  numero: number
  ocupado: boolean
  problema: string | null
  aoLigarOutro: () => void
  aoDesligar: () => void
  aoRetirar: () => void
  aoFechar: () => void
}

function GerirMesa({
  numero,
  ocupado,
  problema,
  aoLigarOutro,
  aoDesligar,
  aoRetirar,
  aoFechar,
}: Props) {
  return (
    <Gaveta
      titulo={`Mesa ${numero}`}
      botao="Ligar outro tablet"
      pronto
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={aoLigarOutro}
      aoFechar={aoFechar}
    >
      <p className={campos.ajuda}>
        Esta mesa tem um tablet. Ao ligar outro, o de agora deixa de funcionar.
      </p>
      <div className={estilos.opcoes}>
        <button type="button" disabled={ocupado} onClick={aoDesligar}>
          <strong>Desligar o tablet</strong>
          Se se perdeu ou foi roubado. Deixa logo de poder pedir.
        </button>
        <button type="button" disabled={ocupado} onClick={aoRetirar}>
          <strong>Retirar a mesa</strong>
          Sai do balcão e desliga o tablet. As vendas dela ficam guardadas, e
          pode repô-la quando quiser.
        </button>
      </div>
    </Gaveta>
  )
}

export default GerirMesa
