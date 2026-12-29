import { useState, type FormEvent } from 'react'
import Icone from '../balcao/Icone'
import type { ItemCompleto } from '../painel/apiPainel'
import { irPara } from '../painel/useCaminho'
import { useSegurarSaida } from '../painel/useSegurarSaida'
import type { Ingrediente, NovaReceita } from './apiStock'
import CampoQuantidade from './CampoQuantidade'
import {
  escreverDinheiro,
  juntarNomes,
  lerInteiro,
  lerQuantidade,
  paraEscrever,
  type QuantidadeEscrita,
} from './medidas'
import campos from './Campos.module.css'
import estilos from './FormularioReceita.module.css'

type Props = {
  item: ItemCompleto
  ingredientes: Ingrediente[]
  aGuardar: boolean
  aoGuardar: (receita: NovaReceita) => void
  aoCriarIngrediente: () => void
}

type Linha = {
  chave: number
  ingrediente: number | null
  escrita: QuantidadeEscrita
}

const NOVA: Omit<Linha, 'chave'> = {
  ingrediente: null,
  escrita: { texto: '', grande: false },
}

function copiar(item: ItemCompleto, ingredientes: Ingrediente[]) {
  const linhas: Linha[] = item.recipe.map((linha, chave) => {
    const medida =
      ingredientes.find(({ id }) => id === linha.ingredient_id)?.unit ?? 'g'
    return {
      chave,
      ingrediente: linha.ingredient_id,
      escrita: paraEscrever(Number(linha.quantity), medida),
    }
  })
  return {
    rende: String(item.recipe_yield),
    linhas: linhas.length > 0 ? linhas : [{ ...NOVA, chave: 0 }],
  }
}

function FormularioReceita({
  item,
  ingredientes,
  aGuardar,
  aoGuardar,
  aoCriarIngrediente,
}: Props) {
  const [inicio] = useState(() => copiar(item, ingredientes))
  const [rende, setRende] = useState(inicio.rende)
  const [linhas, setLinhas] = useState(inicio.linhas)
  const [aSair, setASair] = useState(false)

  const porGuardar = JSON.stringify({ rende, linhas }) !== JSON.stringify(inicio)
  useSegurarSaida(porGuardar, () => setASair(true))

  const mudar = (chave: number, parte: Partial<Linha>) =>
    setLinhas((antes) =>
      antes.map((linha) =>
        linha.chave === chave ? { ...linha, ...parte } : linha,
      ),
    )

  const contas = linhas.map((linha) => {
    const ingrediente = ingredientes.find(({ id }) => id === linha.ingrediente)
    const quantidade = lerQuantidade(linha.escrita)
    const preco = Number(ingrediente?.cost_per_unit ?? 0)
    return {
      ...linha,
      ingrediente,
      quantidade,
      custo: quantidade === null ? 0 : quantidade * preco,
      semPreco: ingrediente !== undefined && preco === 0,
    }
  })
  // Uma linha em que não se tocou não conta. Uma a meio, não deixa guardar.
  const usadas = contas.filter(
    ({ ingrediente, escrita }) =>
      ingrediente !== undefined || escrita.texto.trim() !== '',
  )
  const unidades = lerInteiro(rende)
  const rendeCerto = unidades !== null && unidades >= 1 && unidades <= 1000
  const completa =
    rendeCerto &&
    usadas.every(
      ({ ingrediente, quantidade }) =>
        ingrediente !== undefined && quantidade !== null && quantidade > 0,
    ) &&
    (usadas.length > 0 || item.recipe.length > 0)

  const total = contas.reduce((soma, { custo }) => soma + custo, 0)
  const custo = rendeCerto && total > 0 ? total / unidades : null
  // Com o custo já arredondado, para a conta bater certo com o que se vê.
  const ficam =
    custo === null ? null : Number(item.price) - Math.round(custo * 100) / 100
  const semPreco = contas.filter((linha) => linha.semPreco)

  function submeter(evento: FormEvent) {
    evento.preventDefault()
    if (!completa || unidades === null) return
    aoGuardar({
      recipe_yield: unidades,
      lines: usadas.flatMap(({ ingrediente, quantidade }) =>
        ingrediente === undefined || quantidade === null
          ? []
          : [{ ingredient_id: ingrediente.id, quantity: quantidade.toFixed(3) }],
      ),
    })
  }

  function sair() {
    if (porGuardar) setASair(true)
    else irPara(item.id)
  }

  return (
    <form className={estilos.formulario} onSubmit={submeter}>
      <header className={estilos.topo}>
        <button type="button" aria-label="Voltar ao item" onClick={sair}>
          <Icone nome="voltar" />
        </button>
        <h1>Receita: {item.name_pt}</h1>
      </header>

      <div className={estilos.meio}>
        <div className={estilos.receita}>
          <label className={estilos.rende}>
            Esta receita dá para
            <input
              inputMode="numeric"
              aria-invalid={!rendeCerto}
              value={rende}
              onChange={(evento) => setRende(evento.target.value)}
            />
            {rende.trim() === '1' ? 'unidade' : 'unidades'}
          </label>

          <ul className={estilos.linhas}>
            {contas.map((linha) => (
              <li key={linha.chave} className={campos.campo}>
                <select
                  aria-label="Ingrediente"
                  value={linha.ingrediente?.id ?? ''}
                  onChange={(evento) =>
                    mudar(linha.chave, {
                      ingrediente: Number(evento.target.value) || null,
                      // De litros para ovos, "1,5 L" deixava de fazer sentido.
                      escrita: NOVA.escrita,
                    })
                  }
                >
                  <option value="">Escolha o ingrediente</option>
                  {ingredientes.map(({ id, name }) => (
                    <option
                      key={id}
                      value={id}
                      disabled={linhas.some(
                        (outra) =>
                          outra.chave !== linha.chave &&
                          outra.ingrediente === id,
                      )}
                    >
                      {name}
                    </option>
                  ))}
                </select>
                <CampoQuantidade
                  nome={`Quantidade de ${linha.ingrediente?.name ?? 'ingrediente'}`}
                  medida={linha.ingrediente?.unit ?? 'g'}
                  valor={linha.escrita}
                  aoMudar={(escrita) => mudar(linha.chave, { escrita })}
                />
                <span className={estilos.custo}>
                  {linha.semPreco
                    ? 'sem preço'
                    : linha.custo > 0 && escreverDinheiro(linha.custo)}
                </span>
                <button
                  type="button"
                  className={estilos.tirar}
                  aria-label={`Tirar ${linha.ingrediente?.name ?? 'esta linha'}`}
                  onClick={() =>
                    setLinhas((antes) =>
                      antes.filter(({ chave }) => chave !== linha.chave),
                    )
                  }
                >
                  <Icone nome="lixo" tamanho={21} />
                </button>
              </li>
            ))}
          </ul>

          <div className={estilos.juntar}>
            <button
              type="button"
              onClick={() =>
                setLinhas((antes) => [
                  ...antes,
                  {
                    ...NOVA,
                    chave: Math.max(-1, ...antes.map((l) => l.chave)) + 1,
                  },
                ])
              }
            >
              <Icone nome="mais" />
              Juntar ingrediente
            </button>
            <button type="button" onClick={aoCriarIngrediente}>
              Não está na lista
            </button>
          </div>
        </div>

        <aside className={estilos.contas}>
          <div className={estilos.unidade}>
            <p>Cada unidade custa a fazer</p>
            <strong>{custo === null ? '—' : escreverDinheiro(custo)}</strong>
          </div>
          <div className={estilos.margem}>
            <p>
              Vende-se a <strong>{escreverDinheiro(Number(item.price))}</strong>
            </p>
            {ficam !== null && (
              <p data-perde={ficam < 0}>
                {ficam < 0 ? 'Perde-se' : 'Ficam'}{' '}
                <strong>{escreverDinheiro(Math.abs(ficam))}</strong>
              </p>
            )}
            <p className={estilos.nota}>
              Só conta os ingredientes. Faltam o IVA, a luz, a renda e os
              ordenados.
            </p>
          </div>
          {semPreco.length > 0 && (
            <p className={campos.atencao}>
              <Icone nome="alerta" tamanho={20} />
              Ainda sem preço:{' '}
              {juntarNomes(semPreco.map((l) => l.ingrediente?.name ?? ''))}. O
              custo verdadeiro é maior. O preço entra ao registar uma compra.
            </p>
          )}
        </aside>
      </div>

      <footer className={estilos.fundo} role={aSair ? 'alert' : undefined}>
        {aSair ? (
          <>
            <p>Há mudanças por guardar.</p>
            <button type="button" onClick={() => setASair(false)}>
              Continuar a editar
            </button>
            <button
              type="button"
              className={estilos.perder}
              onClick={() => irPara(item.id)}
            >
              Sair sem guardar
            </button>
          </>
        ) : (
          <>
            {completa && usadas.length === 0 && (
              <p>Sem receita, o item fica escondido dos clientes.</p>
            )}
            <button type="button" onClick={sair}>
              Cancelar
            </button>
            <button
              type="submit"
              className={estilos.guardar}
              disabled={!completa || aGuardar}
            >
              <Icone nome="certo" />
              {aGuardar ? 'A guardar…' : 'Guardar'}
            </button>
          </>
        )}
      </footer>
    </form>
  )
}

export default FormularioReceita
