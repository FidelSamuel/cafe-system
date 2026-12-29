import { useEffect, useEffectEvent, useState } from 'react'

export type Caminho =
  | { tela: 'lista' }
  | { tela: 'categorias' }
  | { tela: 'item'; id: number | null }
  | { tela: 'receita'; id: number }
  | { tela: 'stock' }

function ler(): Caminho {
  if (window.location.hash === '#/stock') return { tela: 'stock' }
  if (window.location.hash === '#/menu/categorias') {
    return { tela: 'categorias' }
  }
  const receita = window.location.hash.match(/^#\/menu\/(\d+)\/receita$/)
  if (receita !== null) return { tela: 'receita', id: Number(receita[1]) }
  const partes = window.location.hash.match(/^#\/menu\/(novo|\d+)$/)
  if (partes === null) return { tela: 'lista' }
  return { tela: 'item', id: partes[1] === 'novo' ? null : Number(partes[1]) }
}

// A tela aberta fica no endereço (#/menu/12). Assim o botão "voltar" do
// celular fecha o item, em vez de sair do painel.
export function useCaminho(aoNavegar: () => void) {
  const [caminho, setCaminho] = useState(ler)

  const aoMudar = useEffectEvent(() => {
    setCaminho(ler())
    aoNavegar()
  })

  useEffect(() => {
    const ouvir = () => aoMudar()
    window.addEventListener('hashchange', ouvir)
    return () => window.removeEventListener('hashchange', ouvir)
  }, [])

  return caminho
}

export function irPara(destino: '' | 'novo' | number | `${number}/receita`): void {
  window.location.hash = destino === '' ? '/menu' : `/menu/${destino}`
}
