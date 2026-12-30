import { useState } from 'react'
import Foto from '../componentes/Foto'
import { escreverProntas } from '../stock/medidas'
import { simplificar } from '../filtrar'
import type { Dados } from '../useDados'
import {
  mudarDisponibilidade,
  type Disponibilidade,
} from './apiBalcao'
import type { Tratar } from './useAcoes'
import estilos from './Esgotados.module.css'

type Escolha = 'tudo' | 'esgotados' | number | null

type Props = {
  sessao: string
  dados: Dados<Disponibilidade[]>
  aTratar: string[]
  tratar: Tratar
  seguro: (acao: () => void) => void
}

function listarFiltros(itens: Disponibilidade[]): [Escolha, string][] {
  const esgotados = itens.filter((item) => !item.available).length
  // A API já manda os itens por ordem de categoria, com os sem categoria no fim.
  const categorias = new Map<Escolha, string>(
    itens.map((item) => [item.category_id, item.category_name_pt ?? 'Outros']),
  )
  return [
    ['tudo', 'Tudo'],
    ['esgotados', `Esgotados · ${esgotados}`],
    ...categorias,
  ]
}

function pertence(item: Disponibilidade, escolha: Escolha): boolean {
  if (escolha === 'tudo') return true
  if (escolha === 'esgotados') return !item.available
  return item.category_id === escolha
}

function Esgotados({
  sessao,
  dados,
  aTratar,
  tratar,
  seguro,
}: Props) {
  const [escolha, setEscolha] = useState<Escolha>('tudo')
  const [busca, setBusca] = useState('')

  if (dados.fase !== 'pronto') {
    return (
      <p>
        {dados.fase === 'erro'
          ? 'Não foi possível mostrar os itens. Continuamos a tentar.'
          : 'A carregar os itens…'}
      </p>
    )
  }

  const procurado = simplificar(busca)
  const visiveis = dados.valor.filter(
    (item) =>
      pertence(item, escolha) && simplificar(item.name_pt).includes(procurado),
  )

  return (
    <>
      <div className={estilos.filtros}>
        <input
          type="search"
          placeholder="Procurar"
          aria-label="Procurar um item"
          value={busca}
          onChange={(evento) => setBusca(evento.target.value)}
        />
        {listarFiltros(dados.valor).map(([filtro, nome]) => (
          <button
            key={filtro}
            type="button"
            aria-pressed={escolha === filtro}
            onClick={() => setEscolha(filtro)}
          >
            {nome}
          </button>
        ))}
      </div>

      {visiveis.length === 0 && (
        <p>
          {escolha === 'esgotados' && busca === ''
            ? 'Não há nada esgotado.'
            : 'Nenhum item com esse nome.'}
        </p>
      )}

      <ul className={estilos.itens}>
        {visiveis.map((item) => {
          const chave = `item ${item.id}`
          return (
            <li key={item.id}>
              <button
                type="button"
                role="switch"
                className={estilos.item}
                aria-checked={item.available}
                disabled={aTratar.includes(chave)}
                onClick={() =>
                  seguro(() =>
                    tratar(chave, () =>
                      mudarDisponibilidade(sessao, item.id, !item.available),
                    ),
                  )
                }
              >
                <span className={estilos.foto}>
                  <Foto endereco={item.image_url} nome={item.name_pt} />
                </span>
                <span className={estilos.nome}>
                  {item.name_pt}
                  <span
                    className={estilos.estado}
                    data-aviso={item.available && item.missing_recipe}
                  >
                    {!item.available
                      ? 'Esgotado'
                      : item.missing_recipe
                        ? 'Falta a receita: não aparece nos tablets'
                        : item.ready === null
                          ? 'À venda'
                          : `À venda · ${escreverProntas(item.ready)}`}
                  </span>
                </span>
                <span className={estilos.interruptor} aria-hidden="true" />
              </button>
            </li>
          )
        })}
      </ul>
    </>
  )
}

export default Esgotados
