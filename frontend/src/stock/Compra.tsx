import { useState } from 'react'
import { lerPreco } from '../painel/itens'
import type { Ingrediente, NovaCompra } from './apiStock'
import CampoQuantidade from './CampoQuantidade'
import Gaveta from './Gaveta'
import {
  escreverCusto,
  escreverQuantidade,
  lerInteiro,
  lerQuantidade,
  type QuantidadeEscrita,
} from './medidas'
import estilos from './Campos.module.css'

type Props = {
  ingredientes: Ingrediente[]
  inicial: number
  ocupado: boolean
  problema: string | null
  aoRegistar: (ingrediente: Ingrediente, compra: NovaCompra) => void
  aoFechar: () => void
}

const VAZIA: QuantidadeEscrita = { texto: '', grande: true }

function Compra({
  ingredientes,
  inicial,
  ocupado,
  problema,
  aoRegistar,
  aoFechar,
}: Props) {
  const [escolhido, setEscolhido] = useState(inicial)
  const [emEmbalagens, setEmEmbalagens] = useState(true)
  const [embalagens, setEmbalagens] = useState('1')
  const [quantidade, setQuantidade] = useState(VAZIA)
  const [total, setTotal] = useState('')
  const [juntar, setJuntar] = useState(true)

  const ingrediente = ingredientes.find(({ id }) => id === escolhido)
  if (ingrediente === undefined) return null
  const { unit } = ingrediente

  // Os ovos não têm "kg": aí o que se escreve são sempre unidades.
  const escrita = { ...quantidade, grande: quantidade.grande && unit !== 'un' }
  const cada = lerQuantidade(escrita)
  const vezes = emEmbalagens ? lerInteiro(embalagens) : 1
  const entram = cada !== null && vezes !== null ? cada * vezes : 0
  const pago = lerPreco(total)
  const precoCerto = total.trim() === '' || pago !== null

  function registar() {
    if (ingrediente === undefined) return
    aoRegistar(ingrediente, {
      quantity: entram.toFixed(3),
      total_paid: pago,
      add_expense: juntar && pago !== null,
    })
  }

  return (
    <Gaveta
      titulo="Registar compra"
      botao="Registar compra"
      pronto={entram > 0 && precoCerto}
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={registar}
      aoFechar={aoFechar}
    >
      <label className={estilos.campo}>
        O que comprou?
        <select
          value={escolhido}
          onChange={(evento) => {
            setEscolhido(Number(evento.target.value))
            setQuantidade(VAZIA)
          }}
        >
          {ingredientes.map(({ id, name }) => (
            <option key={id} value={id}>
              {name}
            </option>
          ))}
        </select>
      </label>

      <div className={estilos.alternativas} role="group" aria-label="Como veio">
        <button
          type="button"
          aria-pressed={emEmbalagens}
          onClick={() => setEmEmbalagens(true)}
        >
          Em embalagens
        </button>
        <button
          type="button"
          aria-pressed={!emEmbalagens}
          onClick={() => setEmEmbalagens(false)}
        >
          {unit === 'un' ? 'À unidade' : 'A peso'}
        </button>
      </div>

      {emEmbalagens ? (
        <div className={estilos.ladoALado}>
          <label className={`${estilos.campo} ${estilos.curto}`}>
            Quantas?
            <input
              inputMode="numeric"
              value={embalagens}
              onFocus={(evento) => evento.target.select()}
              onChange={(evento) => setEmbalagens(evento.target.value)}
            />
          </label>
          <span>de</span>
          <div className={`${estilos.campo} ${estilos.largo}`}>
            Cada uma leva
            <CampoQuantidade
              nome="Cada uma leva"
              medida={unit}
              valor={escrita}
              aoMudar={setQuantidade}
            />
          </div>
        </div>
      ) : (
        <div className={estilos.campo}>
          Quanto trouxe?
          <CampoQuantidade
            nome="Quanto trouxe?"
            medida={unit}
            valor={escrita}
            aoMudar={setQuantidade}
          />
        </div>
      )}

      <label className={estilos.campo}>
        Quanto pagou no total? (€)
        <input
          inputMode="decimal"
          placeholder="1,80"
          aria-invalid={!precoCerto}
          value={total}
          onChange={(evento) => setTotal(evento.target.value)}
        />
      </label>

      {entram > 0 && (
        <dl className={estilos.contas}>
          <div>
            <dt>Entram</dt>
            <dd>{escreverQuantidade(entram, unit)}</dd>
          </div>
          <div>
            <dt>O stock passa a</dt>
            <dd>
              {escreverQuantidade(Number(ingrediente.stock) + entram, unit)}
            </dd>
          </div>
          {pago !== null && (
            <div>
              <dt>Fica a</dt>
              <dd>{escreverCusto(Number(pago) / entram, unit)}</dd>
            </div>
          )}
        </dl>
      )}

      {pago === null ? (
        <p className={estilos.ajuda}>
          Sem o preço, a compra entra só no stock: não vai para as despesas.
        </p>
      ) : (
        <label className={estilos.caixa}>
          <input
            type="checkbox"
            checked={juntar}
            onChange={(evento) => setJuntar(evento.target.checked)}
          />
          Juntar às despesas do mês
        </label>
      )}
    </Gaveta>
  )
}

export default Compra
