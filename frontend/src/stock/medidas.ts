export type Medida = 'g' | 'ml' | 'un'

// O que se escreve num campo: "1,5" e se é em kg (ou L) em vez de g (ou ml).
export type QuantidadeEscrita = { texto: string; grande: boolean }

const GRANDES = { g: 'kg', ml: 'L', un: null }
const PEQUENAS = { g: 'g', ml: 'ml', un: 'un.' }

export function nomesDaMedida(medida: Medida) {
  return { pequena: PEQUENAS[medida], grande: GRANDES[medida] }
}

function escreverNumero(valor: number, casas = 3): string {
  return valor.toLocaleString('pt-PT', { maximumFractionDigits: casas })
}

// A API guarda tudo em g, ml ou unidades. As pessoas pensam em kg e em litros.
export function escreverQuantidade(valor: number, medida: Medida): string {
  const grande = GRANDES[medida]
  if (grande !== null && Math.abs(valor) >= 1000) {
    return `${escreverNumero(valor / 1000)} ${grande}`
  }
  return `${escreverNumero(valor)} ${PEQUENAS[medida]}`
}

export function escreverDinheiro(valor: number): string {
  // Um grama de sal custa décimas de cêntimo: "0,00 €" parecia de graça.
  const casas = valor > 0 && valor < 0.01 ? 4 : 2
  return `${valor.toLocaleString('pt-PT', {
    minimumFractionDigits: 2,
    maximumFractionDigits: casas,
  })} €`
}

// Ninguém compara preços por grama: mostra-se por kg, por litro ou por unidade.
export function escreverCusto(custoBase: number, medida: Medida): string {
  const grande = GRANDES[medida]
  return grande === null
    ? `${escreverDinheiro(custoBase)} por un.`
    : `${escreverDinheiro(custoBase * 1000)} por ${grande}`
}

// "1.500" fica de fora de propósito: tanto pode ser mil e quinhentos como um e meio.
function lerNumero(texto: string): number | null {
  const limpo = texto.trim()
  return /^\d{1,6}(,\d{1,3}|\.\d{1,2})?$/.test(limpo)
    ? Number(limpo.replace(',', '.'))
    : null
}

export function lerQuantidade({
  texto,
  grande,
}: QuantidadeEscrita): number | null {
  const numero = lerNumero(texto)
  if (numero === null) return null
  // Sem arredondar, 1,1 kg davam 1100,0000000000002 g.
  return grande ? Math.round(numero * 1000) : numero
}

export function lerInteiro(texto: string): number | null {
  return /^\d{1,5}$/.test(texto.trim()) ? Number(texto) : null
}

export function paraEscrever(
  valor: number,
  medida: Medida,
): QuantidadeEscrita {
  const grande =
    GRANDES[medida] !== null && valor >= 1000 && Number.isInteger(valor)
  return {
    texto: String(grande ? valor / 1000 : valor).replace('.', ','),
    grande,
  }
}

export function escreverProntas(quantas: number): string {
  if (quantas === 0) return 'nenhuma pronta'
  return quantas === 1 ? '1 pronta' : `${quantas} prontas`
}

export function juntarNomes(nomes: string[]): string {
  return new Intl.ListFormat('pt-PT').format(nomes)
}
