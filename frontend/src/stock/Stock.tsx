import { useCallback, useState } from 'react'
import Icone from '../balcao/Icone'
import type { useAcoes } from '../balcao/useAcoes'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import {
  buscarIngredientes,
  buscarMudancas,
  buscarProdutos,
  contarIngrediente,
  contarProduto,
  guardarIngrediente,
  registarCompra,
  type DadosDoIngrediente,
  type Ingrediente,
  type NovaCompra,
  type Produto,
} from './apiStock'
import Compra from './Compra'
import Contagem from './Contagem'
import EditarIngrediente from './EditarIngrediente'
import Fornada from './Fornada'
import LinhaDoIngrediente from './LinhaDoIngrediente'
import LinhaDoProduto from './LinhaDoProduto'
import Mudancas from './Mudancas'
import { escreverQuantidade } from './medidas'
import estilos from './Stock.module.css'

type Props = {
  sessao: string
  acoes: ReturnType<typeof useAcoes>
  versao: number
  aoPerderSessao: () => void
  aoAvisar: (texto: string) => void
}

const SEPARADORES = {
  ingredientes: 'Ingredientes',
  produtos: 'Produtos prontos',
  mudancas: 'O que mudou',
}

type Separador = keyof typeof SEPARADORES

type Aberta =
  | { gaveta: 'compra'; id: number }
  | { gaveta: 'ingrediente'; ingrediente: Ingrediente | null }
  | { gaveta: 'contar ingrediente'; ingrediente: Ingrediente }
  | { gaveta: 'contar produto'; produto: Produto }
  | { gaveta: 'fornada'; id: number | null }

function resumir(ingredientes: Ingrediente[]): string {
  const total =
    ingredientes.length === 1
      ? '1 ingrediente'
      : `${ingredientes.length} ingredientes`
  const aAcabar = ingredientes.filter(({ low }) => low).length
  return aAcabar === 0 ? total : `${total}, ${aAcabar} a acabar`
}

function Stock({ sessao, acoes, versao, aoPerderSessao, aoAvisar }: Props) {
  const { aTratar, problema, tratar, esquecerProblema } = acoes
  const [separador, setSeparador] = useState<Separador>('ingredientes')
  const [aberta, setAberta] = useState<Aberta | null>(null)

  const buscar = useCallback(async () => {
    const [ingredientes, produtos, mudancas] = await Promise.all([
      buscarIngredientes(sessao),
      buscarProdutos(sessao),
      buscarMudancas(sessao),
    ])
    return { ingredientes, produtos, mudancas }
  }, [sessao])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao, versao)

  if (dados.fase !== 'pronto') {
    return (
      <>
        <h1>Stock</h1>
        <p>
          {dados.fase === 'erro'
            ? 'Não foi possível mostrar o stock. Continuamos a tentar.'
            : 'A carregar o stock…'}
        </p>
      </>
    )
  }

  const { produtos, mudancas } = dados.valor
  const porNome = [...dados.valor.ingredientes].sort((a, b) =>
    a.name.localeCompare(b.name, 'pt'),
  )
  // O que está a acabar vem primeiro: é o que há para fazer.
  const ingredientes = [
    ...porNome.filter(({ low }) => low),
    ...porNome.filter(({ low }) => !low),
  ]

  function abrir(nova: Aberta) {
    esquecerProblema()
    setAberta(nova)
  }

  function fechar() {
    esquecerProblema()
    setAberta(null)
  }

  async function gravar(acao: () => Promise<unknown>, aviso: string) {
    const correuBem = await tratar('stock', acao)
    if (!correuBem) return
    setAberta(null)
    aoAvisar(aviso)
  }

  const comprar = (ingrediente: Ingrediente, compra: NovaCompra) =>
    gravar(
      () => registarCompra(sessao, ingrediente.id, compra),
      `${ingrediente.name}: entraram ${escreverQuantidade(
        Number(compra.quantity),
        ingrediente.unit,
      )}${compra.add_expense ? ' e a despesa ficou registada' : ''}`,
    )

  const guardar = (id: number | null, novo: DadosDoIngrediente) =>
    gravar(
      () => guardarIngrediente(sessao, id, novo),
      `${novo.name} ficou guardado.`,
    )

  const comum = {
    ocupado: aTratar.includes('stock'),
    problema,
    aoFechar: fechar,
  }

  return (
    <>
      <header className={estilos.topo}>
        <h1>Stock</h1>
        <p>{resumir(ingredientes)}</p>
        <button
          type="button"
          className={estilos.novo}
          onClick={() => abrir({ gaveta: 'ingrediente', ingrediente: null })}
        >
          <Icone nome="mais" />
          Novo ingrediente
        </button>
        <button
          type="button"
          className={estilos.fornada}
          onClick={() => abrir({ gaveta: 'fornada', id: null })}
        >
          <Icone nome="forno" />
          Fiz uma fornada
        </button>
      </header>

      <div className={estilos.separadores}>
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

      {separador === 'ingredientes' && (
        <ul className={estilos.lista}>
          {ingredientes.length === 0 && (
            <li className={estilos.vazio}>
              Ainda não há ingredientes. Comece pelos que mais usa: farinha,
              leite, ovos…
            </li>
          )}
          {ingredientes.map((ingrediente) => (
            <LinhaDoIngrediente
              key={ingrediente.id}
              ingrediente={ingrediente}
              aoComprar={() =>
                abrir({ gaveta: 'compra', id: ingrediente.id })
              }
              aoContar={() =>
                abrir({ gaveta: 'contar ingrediente', ingrediente })
              }
              aoEditar={() => abrir({ gaveta: 'ingrediente', ingrediente })}
            />
          ))}
        </ul>
      )}

      {separador === 'produtos' && (
        <ul className={estilos.lista}>
          {produtos.length === 0 && (
            <li className={estilos.vazio}>
              Aqui aparecem os itens que se fazem em fornadas. Isso escolhe-se
              em Menu, ao editar o item, em “Como se conta o stock”.
            </li>
          )}
          {produtos.map((produto) => (
            <LinhaDoProduto
              key={produto.id}
              produto={produto}
              aoProduzir={() => abrir({ gaveta: 'fornada', id: produto.id })}
              aoContar={() => abrir({ gaveta: 'contar produto', produto })}
            />
          ))}
        </ul>
      )}

      {separador === 'mudancas' && <Mudancas mudancas={mudancas} />}

      {aberta?.gaveta === 'compra' && (
        <Compra
          {...comum}
          ingredientes={porNome}
          inicial={aberta.id}
          aoRegistar={comprar}
        />
      )}
      {aberta?.gaveta === 'ingrediente' && (
        <EditarIngrediente
          {...comum}
          ingrediente={aberta.ingrediente}
          aoGuardar={(novo) => guardar(aberta.ingrediente?.id ?? null, novo)}
        />
      )}
      {aberta?.gaveta === 'contar ingrediente' && (
        <Contagem
          {...comum}
          nome={aberta.ingrediente.name}
          medida={aberta.ingrediente.unit}
          atual={Number(aberta.ingrediente.stock)}
          soInteiros={false}
          aoContar={(contado) =>
            gravar(
              () => contarIngrediente(sessao, aberta.ingrediente.id, contado),
              `${aberta.ingrediente.name}: contagem guardada.`,
            )
          }
        />
      )}
      {aberta?.gaveta === 'contar produto' && (
        <Contagem
          {...comum}
          nome={aberta.produto.name_pt}
          medida="un"
          atual={aberta.produto.stock_quantity}
          soInteiros
          aoContar={(contado) =>
            gravar(
              () => contarProduto(sessao, aberta.produto.id, contado),
              `${aberta.produto.name_pt}: contagem guardada.`,
            )
          }
        />
      )}
      {aberta?.gaveta === 'fornada' && (
        <Fornada
          sessao={sessao}
          inicial={aberta.id}
          noPainel
          acoes={acoes}
          aoPerderSessao={aoPerderSessao}
          aoFechar={fechar}
          aoRegistar={(texto) => {
            setAberta(null)
            aoAvisar(texto)
          }}
        />
      )}
    </>
  )
}

export default Stock
