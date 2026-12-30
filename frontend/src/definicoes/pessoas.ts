import type { Pessoa } from './apiDefinicoes'

export function nomeDaPessoa(pessoa: Pessoa): string {
  return pessoa.name ?? pessoa.email
}
