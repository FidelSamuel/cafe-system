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
