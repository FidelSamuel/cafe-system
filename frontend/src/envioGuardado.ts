import type { Linha } from './pedido'

// Se o tablet reiniciar a meio de um envio, retoma-o com a mesma chave.
const NOME = 'envio-por-confirmar'

// Depois disto o cliente já não está à espera: enviar agora só faria confusão.
const VALIDADE = 10 * 60_000

export type EnvioGuardado = {
  codigo: string
  chave: string
  linhas: Linha[]
  quando: number
}

export function guardarEnvio(envio: EnvioGuardado): void {
  try {
    localStorage.setItem(NOME, JSON.stringify(envio))
  } catch (erro) {
    console.error(erro)
  }
}

export function lerEnvio(codigo: string): EnvioGuardado | null {
  try {
    const texto = localStorage.getItem(NOME)
    if (texto === null) return null
    const envio: EnvioGuardado = JSON.parse(texto)
    const serve =
      envio.codigo === codigo && Date.now() - envio.quando < VALIDADE
    return serve ? envio : null
  } catch (erro) {
    console.error(erro)
    return null
  }
}

export function esquecerEnvio(): void {
  try {
    localStorage.removeItem(NOME)
  } catch (erro) {
    console.error(erro)
  }
}
