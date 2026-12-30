import { useState } from 'react'
import Icone from '../balcao/Icone'
import { hojeNoCafe } from '../eventos/datas'
import { formatarDiaDaSemana } from '../formatar'
import { escreverDinheiro } from '../stock/medidas'
import type { Despesa, Pagamentos } from './apiFinancas'
import { resumirVendas, somar, TIPOS } from './contas'
import GraficoDoMes from './GraficoDoMes'
import { escreverDia, listarDias, nomeDoMes, somarMeses } from './meses'
import estilos from './Resumo.module.css'

type Props = {
  mes: string
  pagamentos: Pagamentos[]
  despesas: Despesa[]
  aDescarregar: boolean
  aoVerDespesas: () => void
  aoDescarregar: () => void
}

// Comparar um mês a meio com um mês inteiro enganava: a dezembro, no dia 10, faltava
// sempre muito para novembro. Por isso compara-se só até ao mesmo dia.
function comparar(
  total: number,
  anteriores: Pagamentos[],
  mes: string,
  hoje: string,
): string | null {
  const aMeio = hoje.startsWith(mes)
  const dia = hoje.slice(8)
  const antes = resumirVendas(
    anteriores.filter(({ day }) => !aMeio || day.slice(8) <= dia),
  ).total
  if (antes === 0) return null
  const nome = nomeDoMes(somarMeses(mes, -1))
  const ate = aMeio ? ` até ao dia ${Number(dia)}` : ''
  const mudou = Math.round(((total - antes) / antes) * 100)
  if (mudou === 0) return `O mesmo que em ${nome}${ate}`
  return `${mudou > 0 ? 'Mais' : 'Menos'} ${Math.abs(mudou)}% do que em ${nome}${ate}`
}

function explicarResultado(resultado: number): string {
  if (resultado === 0) return 'Entrou tanto como saiu'
  return resultado > 0
    ? 'Entrou mais do que saiu'
    : 'Saiu mais do que entrou'
}

function Resumo({
  mes,
  pagamentos,
  despesas,
  aDescarregar,
  aoVerDespesas,
  aoDescarregar,
}: Props) {
  const hoje = hojeNoCafe()
  const doMes = pagamentos.filter(({ day }) => day.startsWith(mes))
  const vendas = resumirVendas(doMes)
  const comparacao = comparar(
    vendas.total,
    pagamentos.filter(({ day }) => !day.startsWith(mes)),
    mes,
    hoje,
  )
  const gastos = despesas.filter(({ expense_date }) =>
    expense_date.startsWith(mes),
  )
  const totalGasto = somar(gastos.map(({ amount }) => amount))
  const resultado = Math.round((vendas.total - totalGasto) * 100) / 100

  const dias = listarDias(mes).filter((dia) => dia <= hoje)
  const [escolhido, setEscolhido] = useState(dias[dias.length - 1])
  const posicao = dias.indexOf(escolhido)
  const doDia = resumirVendas(doMes.filter(({ day }) => day === escolhido))

  const porTipo = TIPOS.map(({ tipo, nome }) => ({
    nome,
    total: somar(
      gastos
        .filter(({ category }) => category === tipo)
        .map(({ amount }) => amount),
    ),
  })).filter(({ total }) => total > 0)
  const maior = Math.max(...porTipo.map(({ total }) => total))

  return (
    <div className={estilos.resumo}>
      <div className={estilos.numeros}>
        <section className={estilos.resultado} data-perde={resultado < 0}>
          <h2>Resultado</h2>
          <strong>{escreverDinheiro(resultado)}</strong>
          <p>{explicarResultado(resultado)}</p>
        </section>
        <section>
          <h2>Vendas</h2>
          <strong>{escreverDinheiro(vendas.total)}</strong>
          <p>
            {vendas.pedidos === 1 ? '1 pedido' : `${vendas.pedidos} pedidos`}
            {comparacao && <span>{comparacao}</span>}
          </p>
        </section>
        <section>
          <h2>Despesas</h2>
          <strong>{escreverDinheiro(totalGasto)}</strong>
          <button type="button" onClick={aoVerDespesas}>
            {gastos.length === 1
              ? 'Ver a que registou'
              : `Ver as ${gastos.length} registadas`}
          </button>
        </section>
      </div>

      <div className={estilos.vendas}>
        <section className={estilos.cartao}>
          <h2>Vendas de cada dia (€)</h2>
          <GraficoDoMes
            mes={mes}
            pagamentos={doMes}
            hoje={hoje}
            escolhido={escolhido}
            aoEscolher={setEscolhido}
          />
        </section>

        <section className={estilos.cartao} aria-label="Fecho do dia">
          <div className={estilos.dia}>
            <button
              type="button"
              aria-label="Dia anterior"
              disabled={posicao <= 0}
              onClick={() => setEscolhido(dias[posicao - 1])}
            >
              <Icone nome="voltar" tamanho={20} />
            </button>
            <h2 aria-live="polite">
              {escolhido === hoje
                ? 'Hoje'
                : formatarDiaDaSemana(escolhido, 'pt')}
              <span>{escreverDia(escolhido)}</span>
            </h2>
            <button
              type="button"
              className={estilos.seguinte}
              aria-label="Dia seguinte"
              disabled={posicao === dias.length - 1}
              onClick={() => setEscolhido(dias[posicao + 1])}
            >
              <Icone nome="voltar" tamanho={20} />
            </button>
          </div>
          <dl>
            {doDia.porForma.map(({ nome, total }) => (
              <div key={nome}>
                <dt>{nome}</dt>
                <dd>{escreverDinheiro(total)}</dd>
              </div>
            ))}
            <div className={estilos.total}>
              <dt>
                {doDia.pedidos === 1 ? '1 pedido' : `${doDia.pedidos} pedidos`}
              </dt>
              <dd>{escreverDinheiro(doDia.total)}</dd>
            </div>
          </dl>
          <p className={estilos.nota}>
            Na gaveta deve estar o dinheiro, mais o troco com que começou.
          </p>
        </section>
      </div>

      <div className={estilos.fim}>
        <section className={estilos.cartao}>
          <h2>Para onde foi o dinheiro</h2>
          {porTipo.length === 0 ? (
            <p>Ainda não há despesas neste mês.</p>
          ) : (
            <ul>
              {porTipo.map(({ nome, total }) => (
                <li key={nome}>
                  <span>{nome}</span>
                  <span aria-hidden="true">
                    <i style={{ width: `${(total / maior) * 100}%` }} />
                  </span>
                  <strong>{escreverDinheiro(total)}</strong>
                </li>
              ))}
            </ul>
          )}
        </section>
        <section className={estilos.cartao}>
          <h2>Guardar ou dar ao contabilista</h2>
          <p>
            Um ficheiro de Excel com as vendas, o que se vendeu e as despesas de{' '}
            {nomeDoMes(mes)}, já somado e com a explicação de cada número.
          </p>
          <button
            type="button"
            className={estilos.descarregar}
            disabled={aDescarregar}
            onClick={aoDescarregar}
          >
            <Icone nome="descarregar" />
            {aDescarregar ? 'A preparar…' : 'Descarregar as contas'}
          </button>
        </section>
      </div>

      <p className={estilos.nota}>
        O resultado não é o lucro: os preços incluem o IVA, e só conta as
        despesas que registou.
      </p>
    </div>
  )
}

export default Resumo
