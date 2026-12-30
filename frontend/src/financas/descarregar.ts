import { pedir } from '../api'

const TEMPO_DO_FICHEIRO = 30_000

// Uma ligação normal não leva a sessão, e a API recusava. Por isso o ficheiro vem
// por fetch e só depois se entrega ao navegador, como se fosse uma ligação.
export async function descarregar(
  caminho: string,
  headers: HeadersInit,
  nome: string,
): Promise<void> {
  const resposta = await pedir(caminho, {
    headers,
    signal: AbortSignal.timeout(TEMPO_DO_FICHEIRO),
  })
  const endereco = URL.createObjectURL(await resposta.blob())
  const ligacao = document.createElement('a')
  ligacao.href = endereco
  ligacao.download = nome
  ligacao.click()
  // Só se liberta depois: alguns navegadores ainda estão a ler.
  window.setTimeout(() => URL.revokeObjectURL(endereco), 10_000)
}
