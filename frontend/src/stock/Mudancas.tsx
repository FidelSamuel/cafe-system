import type { Mudanca } from './apiStock'
import { escreverQuantidade } from './medidas'
import estilos from './Mudancas.module.css'

const MOTIVOS: Record<Mudanca['type'], string> = {
  entrada: 'Compra',
  saida: 'Saída',
  producao: 'Fornada',
  venda: 'Venda',
  desperdicio: 'Desperdício',
  ajuste: 'Contagem',
}

// A hora do café, seja qual for o relógio do aparelho.
const LISBOA = { timeZone: 'Europe/Lisbon' }
const DIA = new Intl.DateTimeFormat('pt-PT', {
  ...LISBOA,
  weekday: 'long',
  day: 'numeric',
  month: 'long',
})
const HORA = new Intl.DateTimeFormat('pt-PT', {
  ...LISBOA,
  hour: '2-digit',
  minute: '2-digit',
})

function escreverMudanca({ quantity, unit }: Mudanca): string {
  const valor = Number(quantity)
  const sinal = valor > 0 ? '+' : '−'
  return `${sinal}${escreverQuantidade(Math.abs(valor), unit)}`
}

function Mudancas({ mudancas }: { mudancas: Mudanca[] }) {
  if (mudancas.length === 0) {
    return <p className={estilos.vazio}>Ainda não mudou nada.</p>
  }
  const dias = new Map<string, Mudanca[]>()
  for (const mudanca of mudancas) {
    const dia = DIA.format(new Date(mudanca.created_at))
    dias.set(dia, [...(dias.get(dia) ?? []), mudanca])
  }
  return (
    <div className={estilos.mudancas}>
      {[...dias].map(([dia, doDia]) => (
        <section key={dia}>
          <h2>{dia}</h2>
          <ul>
            {doDia.map((mudanca) => (
              <li key={`${mudanca.kind} ${mudanca.id}`}>
                <time dateTime={mudanca.created_at}>
                  {HORA.format(new Date(mudanca.created_at))}
                </time>
                <div>
                  <strong>{mudanca.name}</strong>
                  <span>
                    {[
                      MOTIVOS[mudanca.type],
                      mudanca.order_number &&
                        `pedido ${mudanca.order_number}`,
                      mudanca.created_by,
                    ]
                      .filter(Boolean)
                      .join(' · ')}
                  </span>
                </div>
                <strong data-entra={Number(mudanca.quantity) > 0}>
                  {escreverMudanca(mudanca)}
                </strong>
              </li>
            ))}
          </ul>
        </section>
      ))}
      {mudancas.length === 100 && (
        <p className={estilos.vazio}>São as últimas 100 mudanças.</p>
      )}
    </div>
  )
}

export default Mudancas
