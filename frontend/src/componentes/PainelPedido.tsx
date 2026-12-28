import { useEffect, useState, type Dispatch } from 'react'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import { somarPrecos, type Acao, type Linha } from '../pedido'
import type { Envio, Recusa } from '../useEnvio'
import { useToqueSeguro } from '../useToqueSeguro'
import EstadoDoEnvio from './EstadoDoEnvio'
import LinhaPedido from './LinhaPedido'
import estilos from './PainelPedido.module.css'

const TEMPO_PARA_DESFAZER = 8_000

type Props = {
  linhas: Linha[]
  esgotados: Set<number>
  envio: Envio
  mudar: Dispatch<Acao>
  aoEnviar: () => void
  aoRepetir: () => void
  aoAcabar: () => void
  aoFechar: () => void
}

function PainelPedido({
  linhas,
  esgotados,
  envio,
  mudar,
  aoEnviar,
  aoRepetir,
  aoAcabar,
  aoFechar,
}: Props) {
  const { idioma, textos } = useIdioma()
  const seguro = useToqueSeguro(envio.fase)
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

  function enviar() {
    setRetirada(null)
    aoEnviar()
  }

  function desfazer() {
    if (retirada === null) return
    mudar({ tipo: 'repor', ...retirada })
    setRetirada(null)
  }

  const avisos: Record<Recusa, string> = {
    esgotado: textos.recusaEsgotado,
    muitos: textos.recusaMuitos,
    outro: textos.recusaOutro,
  }
  const temEsgotado = linhas.some((linha) => esgotados.has(linha.item.id))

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

      {envio.fase !== 'parado' ? (
        <EstadoDoEnvio
          envio={envio}
          aoRepetir={aoRepetir}
          aoContinuar={aoAcabar}
        />
      ) : (
        <>
          {linhas.length === 0 ? (
            <p className={estilos.vazio}>{textos.pedidoVazio}</p>
          ) : (
            <ul className={estilos.linhas}>
              {linhas.map((linha, indice) => (
                <LinhaPedido
                  key={linha.item.id}
                  linha={linha}
                  esgotado={esgotados.has(linha.item.id)}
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

          {envio.recusa && (
            <p className={estilos.recusa} role="alert">
              {avisos[envio.recusa]}
            </p>
          )}

          <div className={estilos.fundo}>
            <div className={estilos.total}>
              <span>{textos.totalDoPedido}</span>
              <strong>{formatarPreco(somarPrecos(linhas), idioma)}</strong>
            </div>
            <button
              type="button"
              className={estilos.enviar}
              disabled={linhas.length === 0 || temEsgotado}
              onClick={() => seguro(enviar)}
            >
              {textos.enviarPedido}
            </button>
          </div>
        </>
      )}
    </aside>
  )
}

export default PainelPedido
