import { useState } from 'react'

const NOME = 'despesas-dispensadas'

function ler(mes: string): number[] {
  try {
    const guardado = JSON.parse(localStorage.getItem(NOME) ?? 'null')
    return guardado?.mes === mes && Array.isArray(guardado.ids)
      ? guardado.ids
      : []
  } catch {
    return []
  }
}

// "Este mês não" é só para o lembrete se calar neste aparelho. Não muda conta
// nenhuma, por isso não precisa de ir para a base de dados.
export function useDispensadas(mes: string) {
  const [dispensadas, setDispensadas] = useState(() => ler(mes))

  function dispensar(id: number) {
    const ids = [...dispensadas, id]
    setDispensadas(ids)
    try {
      localStorage.setItem(NOME, JSON.stringify({ mes, ids }))
    } catch {
      // Sem onde guardar, fica dispensada só até fechar a página.
    }
  }

  return { dispensadas, dispensar }
}
