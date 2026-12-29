// sessionStorage, e não localStorage: ao fechar o separador, a sessão sai do aparelho.
const NOME = 'sessao-do-balcao'

export function lerSessao(): string | null {
  try {
    return sessionStorage.getItem(NOME)
  } catch {
    return null
  }
}

export function guardarSessao(sessao: string): void {
  try {
    sessionStorage.setItem(NOME, sessao)
  } catch (erro) {
    console.error(erro)
  }
}

export function esquecerSessao(): void {
  try {
    sessionStorage.removeItem(NOME)
  } catch (erro) {
    console.error(erro)
  }
}
