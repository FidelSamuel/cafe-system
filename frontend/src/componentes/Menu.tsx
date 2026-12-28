import { useState } from 'react'
import type { ItemCardapio } from '../api'
import { filtrarItens, listarCategorias, type Escolha } from '../filtrar'
import { useIdioma } from '../idioma'
import CartaoItem from './CartaoItem'
import Filtros from './Filtros'
import estilos from './Menu.module.css'

type Props = {
  itens: ItemCardapio[]
  aoAbrir: (item: ItemCardapio) => void
  aoAdicionar: (item: ItemCardapio) => void
}

function Menu({ itens, aoAbrir, aoAdicionar }: Props) {
  const { idioma, textos } = useIdioma()
  const [escolha, setEscolha] = useState<Escolha>('tudo')
  const [busca, setBusca] = useState('')

  const categorias = listarCategorias(itens)
  const temOutros =
    categorias.length > 0 && itens.some((item) => item.category === null)
  const visiveis = filtrarItens(itens, escolha, busca, idioma)

  function limpar() {
    setEscolha('tudo')
    setBusca('')
  }

  return (
    <>
      <div className={estilos.topo}>
        <h1>{textos.menu}</h1>
        <input
          className={estilos.busca}
          type="search"
          placeholder={textos.procurar}
          aria-label={textos.procurar}
          value={busca}
          onChange={(evento) => setBusca(evento.target.value)}
        />
      </div>

      {categorias.length > 0 && (
        <Filtros
          categorias={categorias}
          temOutros={temOutros}
          escolha={escolha}
          aoEscolher={setEscolha}
        />
      )}

      {visiveis.length === 0 ? (
        <div className={estilos.vazio}>
          <p>{textos.nadaEncontrado}</p>
          <button type="button" className={estilos.limpar} onClick={limpar}>
            {textos.verTudo}
          </button>
        </div>
      ) : (
        <ul className={estilos.grelha}>
          {visiveis.map((item) => (
            <CartaoItem
              key={item.id}
              item={item}
              aoAbrir={aoAbrir}
              aoAdicionar={aoAdicionar}
            />
          ))}
        </ul>
      )}
    </>
  )
}

export default Menu
