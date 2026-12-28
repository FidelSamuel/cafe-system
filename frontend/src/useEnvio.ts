import { useEffect, useState } from 'react'
import { enviarPedido, ErroDaApi, type PedidoDaMesa } from './api'
import { esquecerEnvio, guardarEnvio, lerEnvio } from './envioGuardado'
import type { Linha } from './pedido'

const TENTAR_DE_NOVO = 5_000

export type Recusa = 'esgotado' | 'muitos' | 'outro'

export type Envio =
  | { fase: 'parado'; recusa: Recusa | null }
  | { fase: 'a enviar'; chave: string; linhas: Linha[] }
  | { fase: 'sem ligação'; chave: string; linhas: Linha[] }
  | { fase: 'enviado'; pedido: PedidoDaMesa; linhas: Linha[] }

type Opcoes = {
  codigo: string
  aoConfirmar: () => void
  aoRecusar: (linhas: Linha[], recusa: Recusa) => void
  aoPerderCodigo: () => void
}

export function useEnvio({
  codigo,
  aoConfirmar,
  aoRecusar,
  aoPerderCodigo,
}: Opcoes) {
  const [envio, setEnvio] = useState<Envio>(() => {
    const guardado = lerEnvio(codigo)
    return guardado
      ? { fase: 'sem ligação', chave: guardado.chave, linhas: guardado.linhas }
      : { fase: 'parado', recusa: null }
  })

  async function tentar(chave: string, linhas: Linha[]) {
    setEnvio({ fase: 'a enviar', chave, linhas })
    let pedido: PedidoDaMesa
    try {
      pedido = await enviarPedido(
        codigo,
        chave,
        linhas.map((linha) => ({
          menu_item_id: linha.item.id,
          quantity: linha.quantidade,
          notes: linha.nota || null,
        })),
      )
    } catch (erro) {
      console.error(erro)
      if (!(erro instanceof ErroDaApi) || erro.estado >= 500) {
        // Não sabemos se o pedido chegou. Repetir com a mesma chave é seguro:
        // se já chegou, a API devolve o que existe em vez de criar outro.
        setEnvio({ fase: 'sem ligação', chave, linhas })
        return
      }
      esquecerEnvio()
      if (erro.estado === 401) {
        aoPerderCodigo()
        return
      }
      const recusa =
        erro.estado === 409 || erro.estado === 404
          ? 'esgotado'
          : erro.estado === 429
            ? 'muitos'
            : 'outro'
      setEnvio({ fase: 'parado', recusa })
      aoRecusar(linhas, recusa)
      return
    }
    // Fora do try: um erro nosso daqui em diante não pode parecer falta de rede.
    esquecerEnvio()
    setEnvio({ fase: 'enviado', pedido, linhas })
    aoConfirmar()
  }

  useEffect(() => {
    if (envio.fase !== 'sem ligação') return
    const relogio = setTimeout(
      () => tentar(envio.chave, envio.linhas),
      TENTAR_DE_NOVO,
    )
    return () => clearTimeout(relogio)
  })

  return {
    envio,
    enviar: (linhas: Linha[]) => {
      const chave = crypto.randomUUID()
      guardarEnvio({ codigo, chave, linhas, quando: Date.now() })
      tentar(chave, linhas)
    },
    repetir: () => {
      if (envio.fase === 'sem ligação') tentar(envio.chave, envio.linhas)
    },
    acabar: () => setEnvio({ fase: 'parado', recusa: null }),
  }
}
