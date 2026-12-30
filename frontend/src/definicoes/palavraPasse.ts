export const MINIMO = 12

// Palavras curtas e sem acentos: ditam-se em voz alta e escrevem-se em qualquer teclado.
const PALAVRAS = (
  'abelha agulha alface amarelo amora anel areia arroz aveia azeite azul balde ' +
  'banco barco batata baunilha bico bola bolo bosque broa cabra caixa calor ' +
  'caneca canela carta casaco cedro cereja cesta chuva cinema coco colher copo ' +
  'coral cravo dado dedo doce escada espiga estrela farinha farol fatia ' +
  'feira figo filme flor folha forno fruta galo garfo gato girassol goma grilo ' +
  'horta ilha janela jardim jarra lago laranja leite lenha limonada livro lua ' +
  'macaco mala manta mapa mar massa mel melro menta mesa milho moeda morango ' +
  'musgo navio neve ninho nuvem oliva onda ovelha padaria panela papel pardal ' +
  'pedra peixe pera pinhal pipoca ponte porta prato praia quadro queijo ramo ' +
  'rio roda rosa sal sapato serra sino sol sopa tambor telha tigela toalha ' +
  'tomate torre trigo tulipa uva vela vento verde vila violeta'
)
  .split(' ')

// crypto e não Math.random, que é previsível. Os números acima do último múltiplo
// deitam-se fora: com o resto da divisão, as primeiras palavras saíam mais vezes.
function sortear(quantos: number): number {
  const limite = Math.floor(2 ** 32 / quantos) * quantos
  const [numero] = crypto.getRandomValues(new Uint32Array(1))
  return numero < limite ? numero % quantos : sortear(quantos)
}

export function sugerirPalavraPasse(): string {
  const palavras = Array.from(
    { length: 4 },
    () => PALAVRAS[sortear(PALAVRAS.length)],
  )
  return [...palavras, 10 + sortear(90)].join('-')
}
