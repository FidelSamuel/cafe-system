import { useEffect, useState, type Dispatch } from 'react'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import { somarPrecos, type Acao, type Linha } from '../pedido'
import LinhaPedido from './LinhaPedido'
import estilos from './PainelPedido.module.css'

const TEMPO_PARA_DESFAZER = 8_000

type Props = {
  linhas: Linha[]
  mudar: Dispatch<Acao>
  aoFechar: () => void
}

function PainelPedido({ linhas, mudar, aoFechar }: Props) {
  const { idioma, textos } = useIdioma()
  const [retirada, setRetirada] = useState<{
    linha: Linha
    indice: number
  } | null>(null)

  useEffect(() => {
    if (retirada === null) return
    const relogio = setTimeout(() => setRetirada(null), TEMPO_PARA_DESFAZER)
    return () => clearTimeout(relogio)
  }, [retirada])

  function mudarQuantidade(linha: Linha, indice: number, quantidade: number) {
    if (quantidade > 0) {
      mudar({ tipo: 'quantidade', id: linha.item.id, quantidade })
      return
    }
    mudar({ tipo: 'retirar', id: linha.item.id })
    setRetirada({ linha, indice })
  }

  function desfazer() {
    if (retirada === null) return
    mudar({ tipo: 'repor', ...retirada })
    setRetirada(null)
  }

  return (
    <aside className={estilos.painel} aria-labelledby="titulo-pedido">
      <div className={estilos.topo}>
        <h2 id="titulo-pedido" className={estilos.titulo}>
          {textos.oSeuPedido}
        </h2>
        <button
          type="button"
          className={estilos.fechar}
          aria-label={textos.fechar}
          onClick={aoFechar}
        >
          ×
        </button>
      </div>

      {linhas.length === 0 ? (
        <p className={estilos.vazio}>{textos.pedidoVazio}</p>
      ) : (
        <ul className={estilos.linhas}>
          {linhas.map((linha, indice) => (
            <LinhaPedido
              key={linha.item.id}
              linha={linha}
              aoMudarQuantidade={(quantidade) =>
                mudarQuantidade(linha, indice, quantidade)
              }
              aoMudarNota={(nota) =>
                mudar({ tipo: 'nota', id: linha.item.id, nota })
              }
            />
          ))}
        </ul>
      )}

      <div role="status">
        {retirada && (
          <div className={estilos.retirada}>
            <span>
              {textos.retirado(nomeNoIdioma(retirada.linha.item, idioma))}
            </span>
            <button
              type="button"
              className={estilos.desfazer}
              onClick={desfazer}
            >
              {textos.desfazer}
            </button>
          </div>
        )}
      </div>

      <div className={estilos.total}>
        <span>{textos.totalDoPedido}</span>
        <strong>{formatarPreco(somarPrecos(linhas), idioma)}</strong>
      </div>
    </aside>
  )
}

export default PainelPedido
