import type { Disponibilidade } from './apiBalcao'
import Icone from './Icone'
import estilos from './PorConfirmar.module.css'

type Props = {
  itens: Disponibilidade[]
  ocupado: boolean
  aoContar: (item: Disponibilidade) => void
  aoProduzir: (item: Disponibilidade) => void
  aoAcabar: (item: Disponibilidade) => void
}

// O sistema sabe o que foi registado, não o que está na vitrina. Por isso não
// esconde nada sozinho: pergunta, um doce de cada vez para não tapar os pedidos.
function PorConfirmar({
  itens,
  ocupado,
  aoContar,
  aoProduzir,
  aoAcabar,
}: Props) {
  const [item, ...outros] = itens
  if (item === undefined) return null

  return (
    <section className={estilos.aviso} aria-label="Doces por confirmar">
      <Icone nome="alerta" tamanho={28} />
      <div className={estilos.texto}>
        <strong>Ainda há {item.name_pt}?</strong>
        <p>
          Pelas contas não há nenhuma pronta. Continua à venda.
          {outros.length > 0 && ` Falta confirmar mais ${outros.length}.`}
        </p>
      </div>
      <div className={estilos.botoes}>
        <button type="button" disabled={ocupado} onClick={() => aoContar(item)}>
          Ainda há
        </button>
        <button
          type="button"
          disabled={ocupado}
          onClick={() => aoProduzir(item)}
        >
          Fiz mais
        </button>
        <button
          type="button"
          className={estilos.acabou}
          disabled={ocupado}
          onClick={() => aoAcabar(item)}
        >
          Acabou
        </button>
      </div>
    </section>
  )
}

export default PorConfirmar
