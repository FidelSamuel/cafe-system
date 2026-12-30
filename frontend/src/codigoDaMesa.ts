// O código fica guardado neste aparelho, para a mesa se configurar uma só vez.
const NOME = 'codigo-da-mesa'

export function lerCodigo(): string | null {
  try {
    return localStorage.getItem(NOME)
  } catch {
    return null
  }
}

export function guardarCodigo(codigo: string): void {
  try {
    localStorage.setItem(NOME, codigo)
  } catch (erro) {
    console.error(erro)
  }
}

export function esquecerCodigo(): void {
  try {
    localStorage.removeItem(NOME)
  } catch (erro) {
    console.error(erro)
  }
}

const NA_LIGACAO = '#mesa='

// O que vem depois do "#" não sai do aparelho: não vai ao servidor nem fica nos
// registos dele. Por isso o código viaja aí.
export function ligacaoDaMesa(codigo: string): string {
  return `${window.location.origin}/${NA_LIGACAO}${codigo}`
}

export function lerCodigoDaLigacao(): string | null {
  const { hash } = window.location
  return hash.startsWith(NA_LIGACAO)
    ? hash.slice(NA_LIGACAO.length) || null
    : null
}

// Tira-o do endereço, para não ficar à vista do cliente nem no histórico.
export function limparLigacao(): void {
  window.history.replaceState(null, '', window.location.pathname)
}
