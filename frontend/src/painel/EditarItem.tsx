import { useCallback } from 'react'
import type { useAcoes } from '../balcao/useAcoes'
import {
  buscarAlergenios,
  buscarCategorias,
  buscarItem,
  guardarItem,
  type DadosDoItem,
  type ItemCompleto,
} from './apiPainel'
import FormularioItem from './FormularioItem'
import { useDadosComSessao } from './useDadosComSessao'

type Props = {
  sessao: string
  id: number | null
  traduz: boolean
  acoes: ReturnType<typeof useAcoes>
  aoPerderSessao: () => void
  aoGuardar: (item: ItemCompleto) => void
  aoRetirar: (item: ItemCompleto) => void
}

// Vai buscar o que o formulário precisa. O formulário só copia o item uma vez, ao
// abrir: as atualizações seguintes não apagam o que se está a escrever.
function EditarItem({
  sessao,
  id,
  traduz,
  acoes,
  aoPerderSessao,
  aoGuardar,
  aoRetirar,
}: Props) {
  const buscar = useCallback(async () => {
    const [item, categorias, alergenios] = await Promise.all([
      id === null ? null : buscarItem(sessao, id),
      buscarCategorias(sessao),
      buscarAlergenios(),
    ])
    return { item, categorias, alergenios }
  }, [sessao, id])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao)

  async function guardar(novo: DadosDoItem) {
    await acoes.tratar('guardar', async () => {
      aoGuardar(await guardarItem(sessao, id, novo))
    })
  }

  if (dados.fase !== 'pronto') {
    return (
      <p>
        {dados.fase === 'erro' ? (
          <>
            Não foi possível abrir este item. <a href="#/menu">Voltar ao menu</a>
          </>
        ) : (
          'A abrir o item…'
        )}
      </p>
    )
  }
  return (
    <FormularioItem
      sessao={sessao}
      {...dados.valor}
      traduz={traduz}
      aGuardar={acoes.aTratar.length > 0}
      aoGuardar={guardar}
      aoRetirar={aoRetirar}
      aoPerderSessao={aoPerderSessao}
    />
  )
}

export default EditarItem
