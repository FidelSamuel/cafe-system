import { useState } from 'react'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import { MAXIMO_NOTA, somarPrecos, type Linha } from '../pedido'
import estilos from './LinhaPedido.module.css'
import Quantidade from './Quantidade'

type Props = {
  linha: Linha
  aoMudarQuantidade: (quantidade: number) => void
  aoMudarNota: (nota: string) => void
}

function LinhaPedido({ linha, aoMudarQuantidade, aoMudarNota }: Props) {
  const { idioma, textos } = useIdioma()
  const [aEditar, setAEditar] = useState(false)
  const nome = nomeNoIdioma(linha.item, idioma)

  function acabarNota(texto: string) {
    aoMudarNota(texto.trim())
    setAEditar(false)
  }

  return (
    <li className={estilos.linha}>
      <div className={estilos.topo}>
        <h3 className={estilos.nome}>{nome}</h3>
        <span className={estilos.preco}>
          {formatarPreco(somarPrecos([linha]), idioma)}
        </span>
      </div>
      <div className={estilos.baixo}>
        {aEditar ? (
          <textarea
            className={estilos.nota}
            aria-label={`${textos.algumaNota} ${nome}`}
            maxLength={MAXIMO_NOTA}
            defaultValue={linha.nota}
            autoFocus
            onBlur={(evento) => acabarNota(evento.target.value)}
          />
        ) : (
          <button
            type="button"
            className={estilos.abrirNota}
            onClick={() => setAEditar(true)}
          >
            {linha.nota || `+ ${textos.adicionarNota}`}
          </button>
        )}
        <Quantidade
          nome={nome}
          valor={linha.quantidade}
          minimo={0}
          aoMudar={aoMudarQuantidade}
        />
      </div>
    </li>
  )
}

export default LinhaPedido
