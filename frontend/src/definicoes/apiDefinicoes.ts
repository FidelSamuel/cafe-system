import { chamar } from '../api'
import { comSessao, enviar } from '../balcao/apiBalcao'

export type Funcao = 'admin' | 'staff'

export type Pessoa = {
  id: number
  // As contas antigas não têm nome.
  name: string | null
  email: string
  role: Funcao
  active: boolean
}

export type MesaDoPainel = {
  number: number
  active: boolean
  has_tablet: boolean
}

function ler<T>(sessao: string, caminho: string): Promise<T> {
  return chamar(caminho, { headers: comSessao(sessao) })
}

export function buscarPessoas(sessao: string): Promise<Pessoa[]> {
  return ler(sessao, '/users')
}

export function criarPessoa(
  sessao: string,
  dados: { name: string; email: string; role: Funcao; password: string },
): Promise<Pessoa> {
  return enviar('POST', '/users', dados, sessao)
}

export function mudarPessoa(
  sessao: string,
  id: number,
  dados: { name: string; role: Funcao },
): Promise<Pessoa> {
  return enviar('PUT', `/users/${id}`, dados, sessao)
}

export function ligarPessoa(
  sessao: string,
  id: number,
  ligada: boolean,
): Promise<unknown> {
  const acao = ligada ? 'activate' : 'deactivate'
  return enviar('POST', `/users/${id}/${acao}`, {}, sessao)
}

export function darPalavraPasse(
  sessao: string,
  id: number,
  nova: string,
): Promise<void> {
  return enviar(
    'POST',
    `/users/${id}/reset-password`,
    { new_password: nova },
    sessao,
  )
}

export function mudarMinhaPalavraPasse(
  sessao: string,
  atual: string,
  nova: string,
): Promise<void> {
  return enviar(
    'POST',
    '/auth/change-password',
    { current_password: atual, new_password: nova },
    sessao,
  )
}

export function buscarMesas(sessao: string): Promise<MesaDoPainel[]> {
  return ler(sessao, '/tables/devices')
}

export function criarMesa(sessao: string, numero: number): Promise<unknown> {
  return enviar('POST', '/tables', { number: numero }, sessao)
}

export function porMesaAUso(
  sessao: string,
  numero: number,
  emUso: boolean,
): Promise<unknown> {
  return enviar('PUT', `/tables/${numero}/active`, { active: emUso }, sessao)
}

// O código só vem nesta resposta. Na base de dados fica apenas a impressão dele.
export async function criarCodigo(
  sessao: string,
  numero: number,
): Promise<string> {
  const { token } = await enviar<{ token: string }>(
    'POST',
    `/tables/${numero}/device-token`,
    {},
    sessao,
  )
  return token
}

export function desligarTablet(sessao: string, numero: number): Promise<void> {
  return chamar(`/tables/${numero}/device-token`, {
    method: 'DELETE',
    headers: comSessao(sessao),
  })
}
