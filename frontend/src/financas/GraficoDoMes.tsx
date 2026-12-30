import { escreverDinheiro } from '../stock/medidas'
import type { Pagamentos } from './apiFinancas'
import { somar } from './contas'
import { escreverDia, listarDias } from './meses'
import estilos from './GraficoDoMes.module.css'

type Props = {
  mes: string
  pagamentos: Pagamentos[]
  hoje: string
  escolhido: string
  aoEscolher: (dia: string) => void
}

// Um topo redondo (100, 200, 500…) para as linhas da escala terem números simples.
function escolherEscala(maior: number): number[] {
  const bruto = Math.max(maior, 10) / 3
  const potencia = 10 ** Math.floor(Math.log10(bruto))
  const passo =
    [1, 2, 5, 10].map((n) => n * potencia).find((n) => n >= bruto) ?? bruto
  const quantos = Math.ceil(Math.max(maior, 10) / passo)
  return Array.from({ length: quantos + 1 }, (_, i) => i * passo)
}

// Cada barra é um botão da altura do gráfico: no celular são finas demais para se
// acertar só na parte pintada.
function GraficoDoMes({ mes, pagamentos, hoje, escolhido, aoEscolher }: Props) {
  const dias = listarDias(mes).map((dia) => ({
    dia,
    total: somar(
      pagamentos.filter(({ day }) => day === dia).map(({ total }) => total),
    ),
  }))
  const escala = escolherEscala(Math.max(...dias.map(({ total }) => total)))
  const topo = escala[escala.length - 1]

  return (
    <div className={estilos.grafico} role="group" aria-label="Vendas de cada dia">
      <div className={estilos.escala} aria-hidden="true">
        {escala.map((valor) => (
          <span key={valor} style={{ bottom: `${(valor / topo) * 100}%` }}>
            {valor.toLocaleString('pt-PT')}
          </span>
        ))}
      </div>
      <div className={estilos.barras}>
        {escala.slice(1).map((valor) => (
          <span
            key={valor}
            className={estilos.linha}
            style={{ bottom: `${(valor / topo) * 100}%` }}
          />
        ))}
        {dias.map(({ dia, total }) => (
          <button
            key={dia}
            type="button"
            aria-label={`${escreverDia(dia)}: ${escreverDinheiro(total)}`}
            aria-pressed={dia === escolhido}
            // Com o teclado, as setas do cartão ao lado percorrem os dias.
            tabIndex={dia === escolhido ? 0 : -1}
            disabled={dia > hoje}
            onClick={() => aoEscolher(dia)}
          >
            <span
              className={estilos.barra}
              style={{ height: `${(total / topo) * 100}%` }}
            >
              <span className={estilos.valor}>
                {Math.round(total).toLocaleString('pt-PT')} €
              </span>
            </span>
            <span className={estilos.numero} data-sempre={dia === escolhido}>
              {Number(dia.slice(8))}
            </span>
          </button>
        ))}
      </div>
    </div>
  )
}

export default GraficoDoMes
