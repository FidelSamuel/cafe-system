const formatadorEuro = new Intl.NumberFormat('pt-PT', {
  style: 'currency',
  currency: 'EUR',
})

export function formatarPreco(preco: string): string {
  return formatadorEuro.format(Number(preco))
}

const formatadorData = new Intl.DateTimeFormat('pt-PT', {
  day: 'numeric',
  month: 'long',
  timeZone: 'UTC',
})

export function formatarQuando(data: string, hora: string | null): string {
  const dia = formatadorData.format(new Date(data))
  if (hora === null) return dia
  return `${dia} · ${hora.slice(0, 5).replace(':', 'h')}`
}

const formatadorDiaDaSemana = new Intl.DateTimeFormat('pt-PT', {
  weekday: 'long',
  timeZone: 'UTC',
})

export function formatarDiaDaSemana(data: string): string {
  const dia = formatadorDiaDaSemana.format(new Date(data))
  return dia.charAt(0).toUpperCase() + dia.slice(1)
}
