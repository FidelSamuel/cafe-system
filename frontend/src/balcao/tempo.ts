export const MINUTOS_ATE_ATRASAR = 15
export const MINUTOS_ATE_URGENTE = 3

// O relógio do aparelho pode estar um pouco adiantado ou atrasado: nunca dá negativo.
export function minutosDesde(instante: string, agora: number): number {
  return Math.max(0, Math.floor((agora - Date.parse(instante)) / 60_000))
}

export function escreverHaQuanto(instante: string, agora: number): string {
  const minutos = minutosDesde(instante, agora)
  return minutos === 0 ? 'agora mesmo' : `há ${escreverEspera(minutos)}`
}

export function escreverEspera(minutos: number): string {
  if (minutos < 60) return `${minutos} min`
  const dias = Math.floor(minutos / 1440)
  if (dias > 0) return dias === 1 ? '1 dia' : `${dias} dias`
  const resto = String(minutos % 60).padStart(2, '0')
  return `${Math.floor(minutos / 60)} h ${resto}`
}
