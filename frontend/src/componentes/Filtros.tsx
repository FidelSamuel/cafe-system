import type { Categoria } from '../api'
import type { Escolha } from '../filtrar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import estilos from './Filtros.module.css'

type Props = {
  categorias: Categoria[]
  temOutros: boolean
  escolha: Escolha
  aoEscolher: (escolha: Escolha) => void
}

function Filtros({ categorias, temOutros, escolha, aoEscolher }: Props) {
  const { idioma, textos } = useIdioma()
  const botoes: { valor: Escolha; texto: string }[] = [
    { valor: 'tudo', texto: textos.tudo },
    ...categorias.map((c) => ({ valor: c.id, texto: nomeNoIdioma(c, idioma) })),
  ]
  if (temOutros) {
    botoes.push({ valor: 'outros', texto: textos.outros })
  }

  return (
    <div className={estilos.filtros} role="group" aria-label={textos.categorias}>
      {botoes.map((botao) => (
        <button
          key={botao.valor}
          type="button"
          className={estilos.botao}
          aria-pressed={botao.valor === escolha}
          onClick={() => aoEscolher(botao.valor)}
        >
          {botao.texto}
        </button>
      ))}
    </div>
  )
}

export default Filtros
