import type { EventoDoPainel } from './apiEventos'

// As datas são texto ("2027-01-08"), sem horas nem fusos: um evento é num dia.
const UM_DIA = 86_400_000

// A API mostra aos tablets os eventos de hoje até daqui a 29 dias.
const ANTECEDENCIA = 29

const DIA_CURTO = new Intl.DateTimeFormat('pt-PT', {
  day: 'numeric',
  month: 'long',
  timeZone: 'UTC',
})

// O dia em Portugal, seja qual for o relógio do aparelho. O formato sueco é o
// mesmo da API: ano-mês-dia.
export function hojeNoCafe(): string {
  return new Intl.DateTimeFormat('sv-SE', {
    timeZone: 'Europe/Lisbon',
  }).format(new Date())
}

export function somarDias(data: string, dias: number): string {
  return new Date(Date.parse(data) + dias * UM_DIA).toISOString().slice(0, 10)
}

export function diasAte(data: string): number {
  return (Date.parse(data) - Date.parse(hojeNoCafe())) / UM_DIA
}

// Para copiar: o mesmo dia da semana, na primeira semana que ainda não passou.
export function proximaSemana(data: string): string {
  const semanas = Math.max(1, Math.ceil(-diasAte(data) / 7))
  return somarDias(data, semanas * 7)
}

export function escreverDistancia(data: string): string {
  const dias = diasAte(data)
  if (dias === 0) return 'hoje'
  if (dias === 1) return 'amanhã'
  if (dias === -1) return 'foi ontem'
  return dias > 0 ? `daqui a ${dias} dias` : `foi há ${-dias} dias`
}

export type EstadoDoEvento = {
  tipo: 'nos tablets' | 'mais tarde' | 'rascunho' | 'passou'
  texto: string
}

export function verEstado(
  evento: Pick<EventoDoPainel, 'event_date' | 'published'>,
): EstadoDoEvento {
  const dias = diasAte(evento.event_date)
  if (dias < 0) return { tipo: 'passou', texto: 'Já passou' }
  if (!evento.published) return { tipo: 'rascunho', texto: 'Rascunho' }
  if (dias <= ANTECEDENCIA) return { tipo: 'nos tablets', texto: 'Nos tablets' }
  const aparece = new Date(somarDias(evento.event_date, -ANTECEDENCIA))
  return {
    tipo: 'mais tarde',
    texto: `Aparece a ${DIA_CURTO.format(aparece)}`,
  }
}
