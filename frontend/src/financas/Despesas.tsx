import { useState } from 'react'
import Icone from '../balcao/Icone'
import { hojeNoCafe } from '../eventos/datas'
import { escreverDinheiro } from '../stock/medidas'
import type { Despesa, TipoDeDespesa } from './apiFinancas'
import { nomeDoTipo, procurarEsquecidas, somar, TIPOS } from './contas'
import { escreverDia, nomeDoMes, somarMeses } from './meses'
import { useDispensadas } from './useDispensadas'
import separadores from '../stock/Stock.module.css'
import estilos from './Despesas.module.css'

type Props = {
  mes: string
  despesas: Despesa[]
  aoRegistar: (modelo: Despesa) => void
  aoEditar: (despesa: Despesa) => void
}

function Despesas({ mes, despesas, aoRegistar, aoEditar }: Props) {
  const [escolhido, setEscolhido] = useState<TipoDeDespesa | null>(null)
  const { dispensadas, dispensar } = useDispensadas(mes)

  const doMes = despesas.filter(({ expense_date }) =>
    expense_date.startsWith(mes),
  )
  const eAtual = hojeNoCafe().startsWith(mes)
  const esquecidas = eAtual
    ? procurarEsquecidas(
        despesas.filter(({ expense_date }) => !expense_date.startsWith(mes)),
        doMes,
      ).filter(({ id }) => !dispensadas.includes(id))
    : []
  const usados = TIPOS.filter((outro) =>
    doMes.some(({ category }) => category === outro.tipo),
  )
  // Se a última despesa desse tipo for apagada, volta-se a ver todas.
  const tipo = usados.some((outro) => outro.tipo === escolhido)
    ? escolhido
    : null
  const visiveis = doMes.filter(
    ({ category }) => tipo === null || category === tipo,
  )

  return (
    <div className={estilos.despesas}>
      {esquecidas.length > 0 && (
        <section className={estilos.lembrar}>
          <h2>
            <Icone nome="alerta" tamanho={22} />
            Pagou em {nomeDoMes(somarMeses(mes, -1))} e ainda não registou em{' '}
            {nomeDoMes(mes)}
          </h2>
          <ul>
            {esquecidas.map((despesa) => (
              <li key={despesa.id}>
                <p>
                  <strong>{despesa.description}</strong>
                  <span>
                    {escreverDia(despesa.expense_date)},{' '}
                    {escreverDinheiro(Number(despesa.amount))}
                  </span>
                </p>
                <button
                  type="button"
                  className={estilos.dispensar}
                  aria-label={`${despesa.description}: este mês não`}
                  onClick={() => dispensar(despesa.id)}
                >
                  Este mês não
                </button>
                <button
                  type="button"
                  aria-label={`Registar ${despesa.description}`}
                  onClick={() => aoRegistar(despesa)}
                >
                  Registar
                </button>
              </li>
            ))}
          </ul>
        </section>
      )}

      {doMes.length === 0 ? (
        <p>Ainda não há despesas em {nomeDoMes(mes)}.</p>
      ) : (
        <>
          <div className={estilos.filtros}>
            {usados.length > 1 && (
              <div className={separadores.separadores}>
                <button
                  type="button"
                  aria-pressed={tipo === null}
                  onClick={() => setEscolhido(null)}
                >
                  Todas
                </button>
                {usados.map((outro) => (
                  <button
                    key={outro.tipo}
                    type="button"
                    aria-pressed={tipo === outro.tipo}
                    onClick={() => setEscolhido(outro.tipo)}
                  >
                    {outro.nome}
                  </button>
                ))}
              </div>
            )}
            <strong>
              Total {escreverDinheiro(somar(visiveis.map((d) => d.amount)))}
            </strong>
          </div>
          <ul className={estilos.lista}>
            {visiveis.map((despesa) => (
              <li key={despesa.id}>
                {/* A linha toda abre a despesa: não é preciso acertar num botão. */}
                <button type="button" onClick={() => aoEditar(despesa)}>
                  <span className={estilos.dia}>
                    {escreverDia(despesa.expense_date)}
                  </span>
                  <span className={estilos.nome}>
                    <strong>{despesa.description}</strong>
                    <span>
                      {nomeDoTipo(despesa.category)}
                      {despesa.note && ` · ${despesa.note}`}
                    </span>
                  </span>
                  <strong>{escreverDinheiro(Number(despesa.amount))}</strong>
                  <Icone nome="abrir" tamanho={20} />
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  )
}

export default Despesas
