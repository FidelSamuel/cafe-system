import { useCallback, useState } from 'react'
import Icone from '../balcao/Icone'
import type { useAcoes } from '../balcao/useAcoes'
import { hojeNoCafe } from '../eventos/datas'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import {
  apagarDespesa,
  buscarDespesas,
  buscarPagamentos,
  descarregarContas,
  guardarDespesa,
  type DadosDaDespesa,
  type Despesa,
} from './apiFinancas'
import Despesas from './Despesas'
import EditarDespesa from './EditarDespesa'
import LucroPorItem from './LucroPorItem'
import { mesAtual, nomeDoMes, somarMeses } from './meses'
import Resumo from './Resumo'
import separadores from '../stock/Stock.module.css'
import estilos from './Financas.module.css'

type Props = {
  sessao: string
  acoes: ReturnType<typeof useAcoes>
  versao: number
  aoPerderSessao: () => void
  aoAvisar: (texto: string) => void
}

const SEPARADORES = {
  resumo: 'Resumo',
  despesas: 'Despesas',
  lucro: 'Lucro por item',
}

type Separador = keyof typeof SEPARADORES

// id null: ainda não existe. Pode já vir preenchida com a do mês passado.
type Aberta = { id: number | null; inicio: DadosDaDespesa }

function Financas({ sessao, acoes, versao, aoPerderSessao, aoAvisar }: Props) {
  const { aTratar, problema, tratar, esquecerProblema } = acoes
  const [separador, setSeparador] = useState<Separador>('resumo')
  const [mes, setMes] = useState(mesAtual)
  const [aberta, setAberta] = useState<Aberta | null>(null)
  const eAtual = mes >= mesAtual()

  // Vem também o mês anterior: serve para comparar e para lembrar o que falta.
  const buscar = useCallback(async () => {
    const anterior = somarMeses(mes, -1)
    const [pagamentos, despesas] = await Promise.all([
      buscarPagamentos(sessao, anterior, mes),
      buscarDespesas(sessao, anterior, mes),
    ])
    return { mes, pagamentos, despesas }
  }, [sessao, mes])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao, versao)
  // Ao mudar de mês, os números do outro mês não podem ficar à vista.
  const contas =
    dados.fase === 'pronto' && dados.valor.mes === mes ? dados.valor : null

  function abrir(nova: Aberta | null) {
    esquecerProblema()
    setAberta(nova)
  }

  const abrirNova = (modelo?: Despesa) =>
    abrir({
      id: null,
      inicio: {
        description: modelo?.description ?? '',
        amount: modelo?.amount ?? '',
        category: modelo?.category ?? 'servicos',
        // Num mês que já passou, só ela sabe o dia.
        expense_date: eAtual ? hojeNoCafe() : '',
        note: null,
      },
    })

  async function guardar(id: number | null, nova: DadosDaDespesa) {
    const correuBem = await tratar('despesa', () =>
      guardarDespesa(sessao, id, nova),
    )
    if (!correuBem) return
    setAberta(null)
    const onde = nova.expense_date.slice(0, 7)
    aoAvisar(
      onde === mes
        ? `Despesa guardada: ${nova.description}`
        : `Despesa guardada em ${nomeDoMes(onde)}: ${nova.description}`,
    )
  }

  async function apagar(id: number, nome: string) {
    const correuBem = await tratar('despesa', () => apagarDespesa(sessao, id))
    if (!correuBem) return
    setAberta(null)
    aoAvisar(`Despesa apagada: ${nome}`)
  }

  const aDescarregar = aTratar.includes('ficheiro')

  return (
    <>
      <header className={estilos.topo}>
        <h1>Finanças</h1>
        <button
          type="button"
          className={estilos.nova}
          onClick={() => abrirNova()}
        >
          <Icone nome="mais" />
          Nova despesa
        </button>
      </header>

      <div className={estilos.barra}>
        <div className={separadores.separadores}>
          {Object.entries(SEPARADORES).map(([chave, nome]) => (
            <button
              key={chave}
              type="button"
              aria-pressed={separador === chave}
              onClick={() => setSeparador(chave as Separador)}
            >
              {nome}
            </button>
          ))}
        </div>
        {/* O lucro por item é o de agora: não depende do mês. */}
        {separador !== 'lucro' && (
          <div className={estilos.mes}>
            <button
              type="button"
              aria-label="Mês anterior"
              onClick={() => setMes(somarMeses(mes, -1))}
            >
              <Icone nome="voltar" tamanho={22} />
            </button>
            <strong aria-live="polite">
              {nomeDoMes(mes)} de {mes.slice(0, 4)}
            </strong>
            <button
              type="button"
              className={estilos.seguinte}
              aria-label="Mês seguinte"
              disabled={eAtual}
              onClick={() => setMes(somarMeses(mes, 1))}
            >
              <Icone nome="voltar" tamanho={22} />
            </button>
          </div>
        )}
      </div>

      {separador === 'lucro' ? (
        <LucroPorItem
          sessao={sessao}
          versao={versao}
          aoPerderSessao={aoPerderSessao}
        />
      ) : contas === null ? (
        <p>
          {dados.fase === 'erro'
            ? 'Não foi possível mostrar as contas. Continuamos a tentar.'
            : 'A carregar as contas…'}
        </p>
      ) : separador === 'resumo' ? (
        <Resumo
          key={mes}
          mes={mes}
          pagamentos={contas.pagamentos}
          despesas={contas.despesas}
          aDescarregar={aDescarregar}
          aoVerDespesas={() => setSeparador('despesas')}
          aoDescarregar={() =>
            tratar('ficheiro', () => descarregarContas(sessao, mes))
          }
        />
      ) : (
        <Despesas
          key={mes}
          mes={mes}
          despesas={contas.despesas}
          aoRegistar={abrirNova}
          aoEditar={({ id, ...inicio }) => abrir({ id, inicio })}
        />
      )}

      {aberta !== null && (
        <EditarDespesa
          inicio={aberta.inicio}
          existe={aberta.id !== null}
          ocupado={aTratar.includes('despesa')}
          problema={problema}
          aoGuardar={(nova) => guardar(aberta.id, nova)}
          aoApagar={() =>
            aberta.id !== null && apagar(aberta.id, aberta.inicio.description)
          }
          aoFechar={() => abrir(null)}
        />
      )}
    </>
  )
}

export default Financas
