import { useState } from 'react'
import { formatarPreco } from '../formatar'
import type { Chamada, FormaDePagamento } from './apiBalcao'
import { juntarItens, type MesaDoBalcao } from './contas'
import Icone, { type NomeDoIcone } from './Icone'
import { escreverHaQuanto } from './tempo'
import estilos from './ContaDaMesa.module.css'

const FORMAS: { forma: FormaDePagamento; nome: string; icone: NomeDoIcone }[] =
  [
    { forma: 'cash', nome: 'Dinheiro', icone: 'dinheiro' },
    { forma: 'card', nome: 'Multibanco', icone: 'cartao' },
    { forma: 'mbway', nome: 'MB WAY', icone: 'telemovel' },
  ]

type Props = {
  mesa: MesaDoBalcao
  agora: number
  ocupado: boolean
  seguro: (acao: () => void) => void
  aoReceber: (forma: FormaDePagamento) => Promise<boolean>
  aoAtender: (chamada: Chamada) => void
  aoVerPedidos: () => void
  aoFechar: () => void
}

function ContaDaMesa({
  mesa,
  agora,
  ocupado,
  seguro,
  aoReceber,
  aoAtender,
  aoVerPedidos,
  aoFechar,
}: Props) {
  const [forma, setForma] = useState<FormaDePagamento | null>(null)
  const [recebido, setRecebido] = useState<string | null>(null)

  const { numero, total, pedidos, chamadaDaConta } = mesa
  const porEntregar = pedidos.filter((p) => p.status !== 'delivered').length
  const valor = formatarPreco(total, 'pt')

  async function receber(escolhida: FormaDePagamento) {
    const nome = FORMAS.find((f) => f.forma === escolhida)?.nome
    if (await aoReceber(escolhida)) setRecebido(`${valor} · ${nome}`)
  }

  return (
    <section className={estilos.conta} aria-label={`Conta da mesa ${numero}`}>
      <header className={estilos.topo}>
        <span className={estilos.numero} aria-hidden="true">
          {numero}
        </span>
        <div>
          <h2>Mesa {numero}</h2>
          {chamadaDaConta && (
            <p>
              Pediu a conta {escreverHaQuanto(chamadaDaConta.created_at, agora)}
            </p>
          )}
        </div>
        <button
          type="button"
          className={estilos.fechar}
          aria-label="Fechar a conta"
          onClick={aoFechar}
        >
          <Icone nome="fechar" />
        </button>
      </header>

      {recebido !== null ? (
        <div className={estilos.recebido} role="status">
          <Icone nome="certo" tamanho={56} />
          <p className={estilos.grande}>Recebido</p>
          <p>{recebido}</p>
          <button type="button" className={estilos.simples} onClick={aoFechar}>
            Voltar às mesas
          </button>
        </div>
      ) : (
        <>
          {pedidos.length === 0 ? (
            <p className={estilos.vazia}>Esta mesa não tem nada por pagar.</p>
          ) : (
            <ul className={estilos.linhas}>
              {juntarItens(pedidos).map((linha, posicao) => (
                <li key={posicao}>
                  <strong>{linha.quantidade}</strong>
                  <span>{linha.nome}</span>
                  {formatarPreco(linha.valor, 'pt')}
                </li>
              ))}
            </ul>
          )}

          {chamadaDaConta && (
            <button
              type="button"
              className={estilos.simples}
              onClick={() => aoAtender(chamadaDaConta)}
            >
              Já levei a conta (para de tocar)
            </button>
          )}

          {pedidos.length > 0 && (
            <div className={estilos.pagar}>
              <p className={estilos.total}>
                Total <strong>{valor}</strong>
              </p>
              {porEntregar > 0 ? (
                <>
                  <p className={estilos.falta}>
                    {porEntregar === 1
                      ? 'Falta entregar 1 pedido.'
                      : `Falta entregar ${porEntregar} pedidos.`}{' '}
                    Só depois se pode receber.
                  </p>
                  <button
                    type="button"
                    className={estilos.simples}
                    onClick={aoVerPedidos}
                  >
                    Ver os pedidos
                  </button>
                </>
              ) : (
                <>
                  <div role="group" aria-label="Como vai pagar?">
                    <p className={estilos.pergunta}>Como vai pagar?</p>
                    <div className={estilos.formas}>
                      {FORMAS.map((opcao) => (
                        <button
                          key={opcao.forma}
                          type="button"
                          aria-pressed={forma === opcao.forma}
                          disabled={ocupado}
                          onClick={() => setForma(opcao.forma)}
                        >
                          <Icone nome={opcao.icone} tamanho={28} />
                          {opcao.nome}
                        </button>
                      ))}
                    </div>
                  </div>
                  <button
                    type="button"
                    className={estilos.receber}
                    disabled={forma === null || ocupado}
                    onClick={() => seguro(() => forma && receber(forma))}
                  >
                    {forma !== null && <Icone nome="certo" />}
                    {forma === null
                      ? 'Escolha como vai pagar'
                      : ocupado
                        ? 'A registar…'
                        : `Já recebi ${valor}`}
                  </button>
                </>
              )}
            </div>
          )}
        </>
      )}
    </section>
  )
}

export default ContaDaMesa
