import { useCallback, useEffect, useState } from 'react'
import { mudarDisponibilidade } from '../balcao/apiBalcao'
import Icone from '../balcao/Icone'
import type { useAcoes } from '../balcao/useAcoes'
import { simplificar } from '../filtrar'
import {
  buscarCategorias,
  buscarItens,
  mudarPreco,
  type ItemDoPainel,
} from './apiPainel'
import { listarFaltas } from './itens'
import LinhaDoItem from './LinhaDoItem'
import { useDadosComSessao } from './useDadosComSessao'
import estilos from './ListaDoMenu.module.css'

type Filtro = 'tudo' | 'faltas' | 'retirados' | number | null

type Props = {
  sessao: string
  acoes: ReturnType<typeof useAcoes>
  versao: number
  aoPerderSessao: () => void
  aoRepor: (item: ItemDoPainel) => void
}

function resumir(itens: ItemDoPainel[], porCompletar: number): string {
  const total = itens.length === 1 ? '1 item' : `${itens.length} itens`
  return porCompletar === 0 ? total : `${total}, ${porCompletar} por completar`
}

function ListaDoMenu({
  sessao,
  acoes,
  versao,
  aoPerderSessao,
  aoRepor,
}: Props) {
  const { aTratar, tratar } = acoes
  const [escolhido, setEscolhido] = useState<Filtro>('tudo')
  const [busca, setBusca] = useState('')

  const buscar = useCallback(async () => {
    const [itens, retirados, categorias] = await Promise.all([
      buscarItens(sessao, false),
      buscarItens(sessao, true),
      buscarCategorias(sessao),
    ])
    return { itens, retirados, categorias }
  }, [sessao])
  const { dados, recarregar } = useDadosComSessao(buscar, aoPerderSessao)

  // "versao" muda quando se grava alguma coisa: a lista vai buscar o estado novo.
  useEffect(() => {
    if (versao > 0) recarregar()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [versao])

  if (dados.fase !== 'pronto') {
    return (
      <>
        <h1>Menu</h1>
        <p>
          {dados.fase === 'erro'
            ? 'Não foi possível mostrar o menu. Continuamos a tentar.'
            : 'A carregar o menu…'}
        </p>
      </>
    )
  }

  const { itens, retirados, categorias } = dados.valor
  const nomes = new Map(categorias.map((c) => [c.id, c.name_pt]))
  const porCompletar = itens.filter((item) => listarFaltas(item).length > 0)
  const filtros: [Filtro, string][] = [
    ['tudo', 'Tudo'],
    ...categorias
      .filter((c) => itens.some((item) => item.category_id === c.id))
      .map((c): [Filtro, string] => [c.id, c.name_pt]),
  ]
  if (itens.some((item) => item.category_id === null)) {
    filtros.push([null, 'Outros'])
  }
  if (retirados.length > 0) filtros.push(['retirados', 'Retirados'])

  // Ao repor o último item retirado, por exemplo, o botão "Retirados" some.
  // Quem lá estava volta a ver tudo, em vez de uma lista vazia.
  const existe =
    (escolhido === 'faltas' && porCompletar.length > 0) ||
    filtros.some(([valor]) => valor === escolhido)
  const filtro = existe ? escolhido : 'tudo'

  const base =
    filtro === 'retirados'
      ? retirados
      : filtro === 'faltas'
        ? porCompletar
        : itens.filter(
            (item) => filtro === 'tudo' || item.category_id === filtro,
          )
  const procurado = simplificar(busca)
  const visiveis = base
    .filter((item) => simplificar(item.name_pt).includes(procurado))
    // localeCompare sabe que o "É" vem junto do "E", e não depois do "Z".
    .sort((a, b) => a.name_pt.localeCompare(b.name_pt, 'pt'))

  return (
    <>
      <header className={estilos.topo}>
        <h1>Menu</h1>
        <p>{resumir(itens, porCompletar.length)}</p>
        <a className={estilos.novo} href="#/menu/novo">
          <Icone nome="mais" />
          Novo item
        </a>
      </header>

      <div className={estilos.filtros}>
        <input
          type="search"
          placeholder="Procurar"
          aria-label="Procurar um item"
          value={busca}
          onChange={(evento) => setBusca(evento.target.value)}
        />
        {porCompletar.length > 0 && (
          <button
            type="button"
            className={estilos.faltas}
            aria-pressed={filtro === 'faltas'}
            onClick={() => setEscolhido('faltas')}
          >
            <Icone nome="alerta" tamanho={19} />
            Por completar {porCompletar.length}
          </button>
        )}
        {filtros.map(([valor, nome]) => (
          <button
            key={valor}
            type="button"
            aria-pressed={filtro === valor}
            onClick={() => setEscolhido(valor)}
          >
            {nome}
          </button>
        ))}
      </div>

      {visiveis.length === 0 && (
        <p className={estilos.vazio}>
          {busca !== ''
            ? 'Nenhum item com esse nome.'
            : 'O menu ainda está vazio. Comece por adicionar um item.'}
        </p>
      )}

      <ul className={estilos.itens}>
        {visiveis.map((item) => (
          <LinhaDoItem
            key={item.id}
            item={item}
            categoria={nomes.get(item.category_id ?? 0) ?? 'Sem categoria'}
            retirado={filtro === 'retirados'}
            ocupado={aTratar.includes(`item ${item.id}`)}
            aoMudarPreco={(preco) =>
              tratar(`item ${item.id}`, () =>
                mudarPreco(sessao, item.id, preco),
              )
            }
            aoMudarVenda={() =>
              tratar(`item ${item.id}`, () =>
                mudarDisponibilidade(sessao, item.id, !item.available),
              )
            }
            aoRepor={() => aoRepor(item)}
          />
        ))}
      </ul>
    </>
  )
}

export default ListaDoMenu
