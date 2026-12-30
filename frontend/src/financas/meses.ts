import { hojeNoCafe } from '../eventos/datas'

// Um mês é o texto "2026-12"; um dia, "2026-12-29". Assim comparam-se com < e >.
export function mesAtual(): string {
  return hojeNoCafe().slice(0, 7)
}

export function somarMeses(mes: string, quantos: number): string {
  const data = new Date(`${mes}-01`)
  data.setUTCMonth(data.getUTCMonth() + quantos)
  return data.toISOString().slice(0, 7)
}

export function primeiroDia(mes: string): string {
  return `${mes}-01`
}

export function quantosDias(mes: string): number {
  const [ano, numero] = mes.split('-').map(Number)
  // O dia 0 do mês seguinte é o último deste.
  return new Date(Date.UTC(ano, numero, 0)).getUTCDate()
}

export function ultimoDia(mes: string): string {
  return `${mes}-${quantosDias(mes)}`
}

export function listarDias(mes: string): string[] {
  return Array.from(
    { length: quantosDias(mes) },
    (_, i) => `${mes}-${String(i + 1).padStart(2, '0')}`,
  )
}

const MES = new Intl.DateTimeFormat('pt-PT', { month: 'long', timeZone: 'UTC' })
const DIA_E_MES = new Intl.DateTimeFormat('pt-PT', {
  day: 'numeric',
  month: 'long',
  timeZone: 'UTC',
})

export function nomeDoMes(mes: string): string {
  return MES.format(new Date(primeiroDia(mes)))
}

export function escreverDia(dia: string): string {
  return DIA_E_MES.format(new Date(dia))
}
