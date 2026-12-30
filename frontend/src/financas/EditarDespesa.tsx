import { useState } from 'react'
import { diasAte, escreverDistancia } from '../eventos/datas'
import { escreverPreco, lerPreco } from '../painel/itens'
import Gaveta from '../stock/Gaveta'
import type { DadosDaDespesa } from './apiFinancas'
import { TIPOS } from './contas'
import campos from '../stock/Campos.module.css'
import estilos from './EditarDespesa.module.css'

type Props = {
  inicio: DadosDaDespesa
  existe: boolean
  ocupado: boolean
  problema: string | null
  aoGuardar: (dados: DadosDaDespesa) => void
  aoApagar: () => void
  aoFechar: () => void
}

function EditarDespesa({
  inicio,
  existe,
  ocupado,
  problema,
  aoGuardar,
  aoApagar,
  aoFechar,
}: Props) {
  const [dados, setDados] = useState(() => ({
    ...inicio,
    amount: escreverPreco(inicio.amount),
  }))
  const [aApagar, setAApagar] = useState(false)
  const mudar = (parte: Partial<DadosDaDespesa>) =>
    setDados((antes) => ({ ...antes, ...parte }))

  const valor = lerPreco(dados.amount)
  const valorCerto = valor !== null && Number(valor) > 0
  const temData = dados.expense_date !== ''

  return (
    <Gaveta
      titulo={existe ? 'Editar despesa' : 'Nova despesa'}
      botao="Guardar"
      pronto={dados.description.trim() !== '' && valorCerto && temData}
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={() =>
        valor !== null &&
        aoGuardar({
          ...dados,
          description: dados.description.trim(),
          amount: valor,
          note: dados.note?.trim() || null,
        })
      }
      aoFechar={aoFechar}
    >
      <label className={campos.campo}>
        O que pagou?
        <input
          placeholder="Luz"
          maxLength={200}
          value={dados.description}
          onChange={(evento) => mudar({ description: evento.target.value })}
        />
      </label>
      <label className={campos.campo}>
        Quanto? (€)
        <input
          inputMode="decimal"
          placeholder="96,20"
          aria-invalid={dados.amount !== '' && !valorCerto}
          value={dados.amount}
          onFocus={(evento) => evento.target.select()}
          onChange={(evento) => mudar({ amount: evento.target.value })}
        />
      </label>
      <fieldset className={estilos.tipos}>
        <legend>Tipo</legend>
        {TIPOS.map(({ tipo, nome }) => (
          <button
            key={tipo}
            type="button"
            aria-pressed={dados.category === tipo}
            onClick={() => mudar({ category: tipo })}
          >
            {nome}
          </button>
        ))}
      </fieldset>
      {dados.category === 'compras' && !existe && (
        <p className={campos.ajuda}>
          Comprou ingredientes? Registe em Stock, em “Comprei”: a despesa entra
          aqui sozinha.
        </p>
      )}
      {dados.category === 'servicos' && (
        <p className={campos.ajuda}>Luz, água, gás, internet, seguro…</p>
      )}
      <div>
        <label className={campos.campo}>
          Dia
          <input
            type="date"
            max="2100-12-31"
            value={dados.expense_date}
            onChange={(evento) => mudar({ expense_date: evento.target.value })}
          />
        </label>
        {temData && diasAte(dados.expense_date) !== 0 && (
          <p className={estilos.quando}>
            {escreverDistancia(dados.expense_date)}
          </p>
        )}
      </div>
      <label className={campos.campo}>
        Nota (se quiser)
        <input
          maxLength={500}
          value={dados.note ?? ''}
          onChange={(evento) => mudar({ note: evento.target.value })}
        />
      </label>

      {existe && !aApagar && (
        <button
          type="button"
          className={estilos.apagar}
          onClick={() => setAApagar(true)}
        >
          Apagar esta despesa
        </button>
      )}
      {aApagar && (
        <div className={estilos.confirmar} role="alert">
          <p>
            Apagar? Não se pode recuperar. Se veio de uma compra, o ingrediente
            continua no Stock.
          </p>
          <button type="button" onClick={() => setAApagar(false)}>
            Não apagar
          </button>
          <button
            type="button"
            className={estilos.sim}
            disabled={ocupado}
            onClick={aoApagar}
          >
            Apagar
          </button>
        </div>
      )}
    </Gaveta>
  )
}

export default EditarDespesa
