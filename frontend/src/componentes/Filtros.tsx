import type { Categoria } from '../api'
import type { Escolha } from '../filtrar'
import estilos from './Filtros.module.css'

type Props = {
  categorias: Categoria[]
  temOutros: boolean
  escolha: Escolha
  aoEscolher: (escolha: Escolha) => void
}

function Filtros({ categorias, temOutros, escolha, aoEscolher }: Props) {
  const botoes: { valor: Escolha; texto: string }[] = [
    { valor: 'tudo', texto: 'Tudo' },
    ...categorias.map((c) => ({ valor: c.id, texto: c.name_pt })),
  ]
  if (temOutros) {
    botoes.push({ valor: 'outros', texto: 'Outros' })
  }

  return (
    <div className={estilos.filtros} role="group" aria-label="Categorias">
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