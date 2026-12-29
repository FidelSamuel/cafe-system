import { useCallback, useState } from 'react'
import type { useAcoes } from '../balcao/useAcoes'
import { buscarItem } from '../painel/apiPainel'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import {
  buscarIngredientes,
  guardarIngrediente,
  guardarReceita,
  type DadosDoIngrediente,
  type NovaReceita,
} from './apiStock'
import EditarIngrediente from './EditarIngrediente'
import FormularioReceita from './FormularioReceita'

type Props = {
  sessao: string
  id: number
  acoes: ReturnType<typeof useAcoes>
  versao: number
  aoPerderSessao: () => void
  aoGuardar: (nome: string) => void
}

function Receita({
  sessao,
  id,
  acoes,
  versao,
  aoPerderSessao,
  aoGuardar,
}: Props) {
  const { aTratar, problema, tratar, esquecerProblema } = acoes
  const [aCriar, setACriar] = useState(false)
  const buscar = useCallback(async () => {
    const [item, ingredientes] = await Promise.all([
      buscarItem(sessao, id),
      buscarIngredientes(sessao),
    ])
    return { item, ingredientes }
  }, [sessao, id])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao, versao)

  if (dados.fase !== 'pronto') {
    return (
      <p>
        {dados.fase === 'erro' ? (
          <>
            Não foi possível abrir a receita. <a href="#/menu">Voltar ao menu</a>
          </>
        ) : (
          'A abrir a receita…'
        )}
      </p>
    )
  }

  const { item, ingredientes } = dados.valor
  if (item.stock_mode === 'none') {
    return (
      <p>
        {item.name_pt} não conta stock, por isso não tem receita.{' '}
        <a href={`#/menu/${id}`}>Mudar isso no item</a>
      </p>
    )
  }

  async function guardar(receita: NovaReceita) {
    const correuBem = await tratar('receita', () =>
      guardarReceita(sessao, id, receita),
    )
    if (correuBem) aoGuardar(item.name_pt)
  }

  async function criar(novo: DadosDoIngrediente) {
    const correuBem = await tratar('ingrediente', () =>
      guardarIngrediente(sessao, null, novo),
    )
    if (correuBem) setACriar(false)
  }

  function mostrarNovo(aberto: boolean) {
    esquecerProblema()
    setACriar(aberto)
  }

  return (
    <>
      <FormularioReceita
        item={item}
        ingredientes={ingredientes}
        aGuardar={aTratar.length > 0}
        aoGuardar={guardar}
        aoCriarIngrediente={() => mostrarNovo(true)}
      />
      {aCriar && (
        <EditarIngrediente
          ingrediente={null}
          ocupado={aTratar.length > 0}
          problema={problema}
          aoGuardar={criar}
          aoFechar={() => mostrarNovo(false)}
        />
      )}
    </>
  )
}

export default Receita
