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

// Aqui a hora é um instante real, por isso mostra-se sempre a de Portugal.
export function formatarHora(instante: string, idioma: Idioma): string {
  const hora = new Intl.DateTimeFormat('pt-PT', {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Europe/Lisbon',
  }).format(new Date(instante))
  return idioma === 'pt' ? hora.replace(':', 'h') : hora
}

export function numeroDoPedido(completo: string): number {
  return Number(completo.split('-').at(-1))
}
