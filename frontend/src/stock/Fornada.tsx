import { useCallback, useState } from 'react'
import Icone from '../balcao/Icone'
import type { useAcoes } from '../balcao/useAcoes'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import { buscarProdutos, registarFornada, type Produto } from './apiStock'
import Gaveta from './Gaveta'
import { escreverQuantidade, juntarNomes, lerInteiro } from './medidas'
import campos from './Campos.module.css'
import estilos from './Fornada.module.css'

type Props = {
  sessao: string
  inicial: number | null
  noPainel: boolean
  acoes: Pick<ReturnType<typeof useAcoes>, 'aTratar' | 'problema' | 'tratar'>
  aoPerderSessao: () => void
  aoRegistar: (texto: string) => void
  aoFechar: () => void
}

function calcularGastos(produto: Produto | undefined, unidades: number) {
  return (produto?.recipe ?? []).map((linha) => {
    const gasta = Number(linha.per_unit) * unidades
    return { ...linha, gasta, fica: Number(linha.stock) - gasta }
  })
}

// Usada no painel e no balcão: quem tira os doces do forno é que os regista.
function Fornada({
  sessao,
  inicial,
  noPainel,
  acoes,
  aoPerderSessao,
  aoRegistar,
  aoFechar,
}: Props) {
  const [escolhido, setEscolhido] = useState(inicial)
  // Enquanto ninguém mexer, são as unidades que a receita dá.
  const [escritas, setEscritas] = useState<string | null>(null)
  const buscar = useCallback(() => buscarProdutos(sessao), [sessao])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao)

  const produtos = dados.fase === 'pronto' ? dados.valor : []
  // Se só há um, não há nada para escolher.
  const produto =
    produtos.length === 1
      ? produtos[0]
      : produtos.find(({ id }) => id === escolhido)
  const texto = escritas ?? String(produto?.recipe_yield ?? 1)
  const unidades = lerInteiro(texto) ?? 0
  const gastos = calcularGastos(produto, unidades)
  const emFalta = gastos.filter(({ fica }) => fica < 0)
  const aAcabar = gastos.filter(({ fica, gasta }) => fica >= 0 && fica < gasta)
  const pronto = gastos.length > 0 && unidades > 0

  async function registar() {
    if (produto === undefined) return
    const correuBem = await acoes.tratar('fornada', () =>
      registarFornada(sessao, produto.id, unidades),
    )
    if (correuBem) {
      aoRegistar(
        `${produto.name_pt}: mais ${unidades} ${unidades === 1 ? 'pronta' : 'prontas'}`,
      )
    }
  }

  return (
    <Gaveta
      titulo="Fiz uma fornada"
      botao={
        pronto && unidades > 1
          ? `Registar ${unidades} unidades`
          : 'Registar a fornada'
      }
      pronto={pronto}
      ocupado={acoes.aTratar.includes('fornada')}
      problema={acoes.problema}
      aoConfirmar={registar}
      aoFechar={aoFechar}
    >
      {dados.fase !== 'pronto' && (
        <p>
          {dados.fase === 'erro'
            ? 'Não foi possível mostrar os produtos. Continuamos a tentar.'
            : 'A carregar…'}
        </p>
      )}
      {dados.fase === 'pronto' && produtos.length === 0 && (
        <p className={campos.ajuda}>
          Ainda nenhum item se faz em fornadas. Isso escolhe-se no painel, em
          Menu, ao editar o item.
        </p>
      )}
      {produtos.length > 0 && (
        <label className={campos.campo}>
          O que saiu do forno?
          <select
            value={produto?.id ?? ''}
            onChange={(evento) => {
              setEscolhido(Number(evento.target.value) || null)
              setEscritas(null)
            }}
          >
            <option value="">Escolha</option>
            {produtos.map(({ id, name_pt }) => (
              <option key={id} value={id}>
                {name_pt}
              </option>
            ))}
          </select>
        </label>
      )}
      {produto !== undefined && produto.recipe.length === 0 && (
        <p className={campos.atencao}>
          <Icone nome="alerta" tamanho={20} />
          Falta a receita deste item.
          {!noPainel && ' Quem gere o café escreve-a no painel.'}
        </p>
      )}
      {noPainel && produto?.recipe.length === 0 && (
        <a className={estilos.receita} href={`#/menu/${produto.id}/receita`}>
          Escrever a receita
        </a>
      )}
      {produto !== undefined && produto.recipe.length > 0 && (
        <>
          <div className={campos.campo}>
            Quantas unidades?
            <div className={estilos.contador}>
              <button
                type="button"
                aria-label="Menos uma"
                disabled={unidades <= 1}
                onClick={() => setEscritas(String(unidades - 1))}
              >
                −
              </button>
              <input
                inputMode="numeric"
                aria-label="Quantas unidades?"
                // Ao tocar, o número fica marcado: escreve-se logo por cima.
                onFocus={(evento) => evento.target.select()}
                value={texto}
                onChange={(evento) => setEscritas(evento.target.value)}
              />
              <button
                type="button"
                aria-label="Mais uma"
                onClick={() => setEscritas(String(unidades + 1))}
              >
                +
              </button>
            </div>
          </div>
          <div hidden={unidades === 0}>
            <div className={estilos.titulos}>
              <span>Sai do stock</span>
              <span>Fica</span>
            </div>
            <ul className={estilos.gastos}>
              {gastos.map((linha) => (
                <li
                  key={linha.ingredient_id}
                  data-pouco={linha.fica < linha.gasta}
                >
                  <strong>{linha.name}</strong>
                  <span>gasta {escreverQuantidade(linha.gasta, linha.unit)}</span>
                  <strong>{escreverQuantidade(linha.fica, linha.unit)}</strong>
                </li>
              ))}
            </ul>
          </div>
          {emFalta.length > 0 && (
            <p className={campos.atencao}>
              <Icone nome="alerta" tamanho={20} />
              Pelas contas, não havia que chegasse:{' '}
              {juntarNomes(emFalta.map(({ name }) => name))}. Pode registar na
              mesma, mas convém contar o que há.
            </p>
          )}
          {emFalta.length === 0 && aAcabar.length > 0 && (
            <p className={campos.atencao}>
              <Icone nome="alerta" tamanho={20} />
              Já não chega para outra fornada igual:{' '}
              {juntarNomes(aAcabar.map(({ name }) => name))}.
            </p>
          )}
        </>
      )}
    </Gaveta>
  )
}

export default Fornada
