import { LOCALIDADES, type Idioma } from './idioma'

export function formatarPreco(preco: string, idioma: Idioma): string {
  return new Intl.NumberFormat(LOCALIDADES[idioma], {
    style: 'currency',
    currency: 'EUR',
  }).format(Number(preco))
}

export function formatarQuando(
  data: string,
  hora: string | null,
  idioma: Idioma,
): string {
  const dia = new Intl.DateTimeFormat(LOCALIDADES[idioma], {
    day: 'numeric',
    month: 'long',
    timeZone: 'UTC',
  }).format(new Date(data))
  if (hora === null) return dia

  const horaCurta = hora.slice(0, 5)
  return `${dia} · ${idioma === 'pt' ? horaCurta.replace(':', 'h') : horaCurta}`
}

export function formatarDiaDaSemana(data: string, idioma: Idioma): string {
  const dia = new Intl.DateTimeFormat(LOCALIDADES[idioma], {
    weekday: 'long',
    timeZone: 'UTC',
  }).format(new Date(data))
  return dia.charAt(0).toUpperCase() + dia.slice(1)
}
