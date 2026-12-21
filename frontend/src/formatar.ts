const formatadorEuro = new Intl.NumberFormat('pt-PT', {
  style: 'currency',
  currency: 'EUR',
})

export function formatarPreco(preco: string): string {
  return formatadorEuro.format(Number(preco))
}