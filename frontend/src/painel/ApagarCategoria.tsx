import { useState } from 'react'
import type { CategoriaDoPainel } from './apiPainel'
import estilos from './Categorias.module.css'

type Props = {
  categoria: CategoriaDoPainel
  outras: CategoriaDoPainel[]
  ocupado: boolean
  aoApagar: (destino: number | null) => void
  aoCancelar: () => void
}

// Apagar uma categoria nunca apaga itens: escolhe-se para onde eles vão.
function ApagarCategoria({
  categoria,
  outras,
  ocupado,
  aoApagar,
  aoCancelar,
}: Props) {
  const [destino, setDestino] = useState<number | null>(null)
  const temItens = categoria.item_count > 0
  const semSaida = temItens && outras.length === 0

  return (
    <div className={estilos.aberto}>
      {!temItens && <p>Apagar “{categoria.name_pt}”? Não tem itens.</p>}
      {semSaida && (
        <p>
          Ainda tem itens e não há outra categoria para os receber. Crie uma
          primeiro.
        </p>
      )}
      {temItens && !semSaida && (
        <label className={estilos.destino}>
          {categoria.item_count === 1
            ? 'Para onde vai o item que lá está?'
            : `Para onde vão os ${categoria.item_count} itens que lá estão?`}
          <select
            value={destino ?? ''}
            onChange={(evento) =>
              setDestino(Number(evento.target.value) || null)
            }
          >
            <option value="">Escolha a categoria</option>
            {outras.map((outra) => (
              <option key={outra.id} value={outra.id}>
                {outra.name_pt}
              </option>
            ))}
          </select>
        </label>
      )}
      <div className={estilos.botoes}>
        <button type="button" onClick={aoCancelar}>
          Cancelar
        </button>
        {!semSaida && (
          <button
            type="button"
            className={estilos.confirmar}
            disabled={ocupado || (temItens && destino === null)}
            onClick={() => aoApagar(destino)}
          >
            {temItens ? 'Mover e apagar' : 'Apagar'}
          </button>
        )}
      </div>
    </div>
  )
}

export default ApagarCategoria
