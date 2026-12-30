import { chamar, type Evento } from '../api'
import { comSessao, enviar } from '../balcao/apiBalcao'

export type EventoDoPainel = Evento & {
  published: boolean
  auto_translated: string[]
}

// Vai sempre completo: a API substitui o evento inteiro.
export type DadosDoEvento = Omit<EventoDoPainel, 'id' | 'auto_translated'>

export function buscarTodosOsEventos(
  sessao: string,
): Promise<EventoDoPainel[]> {
  return chamar('/events', { headers: comSessao(sessao) })
}

export function guardarEvento(
  sessao: string,
  id: number | null,
  dados: DadosDoEvento,
): Promise<EventoDoPainel> {
  return id === null
    ? enviar('POST', '/events', dados, sessao)
    : enviar('PUT', `/events/${id}`, dados, sessao)
}

export function apagarEvento(sessao: string, id: number): Promise<void> {
  return chamar(`/events/${id}`, {
    method: 'DELETE',
    headers: comSessao(sessao),
  })
}
