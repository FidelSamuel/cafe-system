import { useCallback, useState } from 'react'
import Icone from '../balcao/Icone'
import type { useAcoes } from '../balcao/useAcoes'
import {
  apagarCategoria,
  buscarCategorias,
  guardarCategoria,
  ordenarCategorias,
  type CategoriaDoPainel,
  type DadosDaCategoria,
} from './apiPainel'
import ApagarCategoria from './ApagarCategoria'
import FormularioCategoria from './FormularioCategoria'
import { useDadosComSessao } from './useDadosComSessao'
import estilos from './Categorias.module.css'

type Props = {
  sessao: string
  acoes: ReturnType<typeof useAcoes>
  versao: number
  traduz: boolean
  aoPerderSessao: () => void
}

// Uma coisa de cada vez: ou se edita, ou se apaga, ou se cria.
type Aberta = { acao: 'editar' | 'apagar'; id: number } | { acao: 'criar' }

function descrever(categoria: CategoriaDoPainel): string {
  const itens =
    categoria.item_count === 1 ? '1 item' : `${categoria.item_count} itens`
  const faltas = [
    categoria.name_en === null && 'inglês',
    categoria.name_es === null && 'espanhol',
  ].filter((falta) => falta !== false)
  return faltas.length === 0 ? itens : `${itens} · falta ${faltas.join(' e ')}`
}

function trocar(ids: number[], de: number, para: number): number[] {
  const novos = [...ids]
  ;[novos[de], novos[para]] = [novos[para], novos[de]]
  return novos
}

function Categorias({
  sessao,
  acoes,
  versao,
  traduz,
  aoPerderSessao,
}: Props) {
  const { aTratar, tratar } = acoes
  const [aberta, setAberta] = useState<Aberta | null>(null)
  const buscar = useCallback(() => buscarCategorias(sessao), [sessao])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao, versao)

  const ocupado = aTratar.length > 0
  const categorias = dados.fase === 'pronto' ? dados.valor : []
  const ids = categorias.map((categoria) => categoria.id)

  async function guardar(id: number | null, novos: DadosDaCategoria) {
    const correuBem = await tratar('categoria', () =>
      guardarCategoria(sessao, id, novos),
    )
    if (correuBem) setAberta(null)
  }

  async function apagar(id: number, destino: number | null) {
    const correuBem = await tratar('categoria', () =>
      apagarCategoria(sessao, id, destino),
    )
    if (correuBem) setAberta(null)
  }

  const mover = (de: number, para: number) =>
    tratar('categoria', () =>
      ordenarCategorias(sessao, trocar(ids, de, para)),
    )

  return (
    <>
      <header className={estilos.topo}>
        <a href="#/menu" aria-label="Voltar ao menu">
          <Icone nome="voltar" />
        </a>
        <h1>Categorias</h1>
        <button
          type="button"
          disabled={dados.fase !== 'pronto'}
          onClick={() => setAberta({ acao: 'criar' })}
        >
          <Icone nome="mais" />
          Nova
        </button>
      </header>

      {dados.fase !== 'pronto' && (
        <p>
          {dados.fase === 'erro'
            ? 'Não foi possível mostrar as categorias. Continuamos a tentar.'
            : 'A carregar as categorias…'}
        </p>
      )}
      {dados.fase === 'pronto' && categorias.length === 0 && (
        <p>Ainda não há categorias. Sem elas, o menu aparece todo junto.</p>
      )}
      {categorias.length > 1 && (
        <p className={estilos.ajuda}>
          É por esta ordem que aparecem nos tablets.
        </p>
      )}

      <ul className={estilos.lista}>
        {aberta?.acao === 'criar' && (
          <li className={estilos.cartao}>
            <FormularioCategoria
              categoria={null}
              // Fica no fim. O 1000 é o máximo que a API aceita.
              ordem={Math.min(
                1000,
                Math.max(0, ...categorias.map((c) => c.sort_order)) + 1,
              )}
              ocupado={ocupado}
              traduz={traduz}
              aoGuardar={(novos) => guardar(null, novos)}
              aoCancelar={() => setAberta(null)}
            />
          </li>
        )}
        {categorias.map((categoria, posicao) => {
          const { id, name_pt } = categoria
          const acao =
            aberta && 'id' in aberta && aberta.id === id ? aberta.acao : null
          return (
            <li key={id} className={estilos.cartao}>
              <div className={estilos.linha}>
                <button
                  type="button"
                  className={estilos.mover}
                  aria-label={`Subir ${name_pt}`}
                  disabled={ocupado || posicao === 0}
                  onClick={() => mover(posicao, posicao - 1)}
                >
                  <Icone nome="subir" />
                </button>
                <button
                  type="button"
                  className={estilos.mover}
                  aria-label={`Descer ${name_pt}`}
                  disabled={ocupado || posicao === categorias.length - 1}
                  onClick={() => mover(posicao, posicao + 1)}
                >
                  <Icone nome="descer" />
                </button>
                <div className={estilos.nome}>
                  <strong>{name_pt}</strong>
                  <span>{descrever(categoria)}</span>
                </div>
                {acao === null && (
                  <>
                    <button
                      type="button"
                      aria-label={`Editar ${name_pt}`}
                      onClick={() => setAberta({ acao: 'editar', id })}
                    >
                      Editar
                    </button>
                    <button
                      type="button"
                      className={estilos.apagar}
                      aria-label={`Apagar ${name_pt}`}
                      onClick={() => setAberta({ acao: 'apagar', id })}
                    >
                      Apagar
                    </button>
                  </>
                )}
              </div>
              {acao === 'editar' && (
                <FormularioCategoria
                  categoria={categoria}
                  ordem={categoria.sort_order}
                  ocupado={ocupado}
                  traduz={traduz}
                  aoGuardar={(novos) => guardar(id, novos)}
                  aoCancelar={() => setAberta(null)}
                />
              )}
              {acao === 'apagar' && (
                <ApagarCategoria
                  categoria={categoria}
                  outras={categorias.filter((outra) => outra.id !== id)}
                  ocupado={ocupado}
                  aoApagar={(destino) => apagar(id, destino)}
                  aoCancelar={() => setAberta(null)}
                />
              )}
            </li>
          )
        })}
      </ul>
    </>
  )
}

export default Categorias
