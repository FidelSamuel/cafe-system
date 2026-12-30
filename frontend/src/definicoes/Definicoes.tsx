import { useCallback, useState } from 'react'
import { buscarConta } from '../balcao/apiBalcao'
import Icone from '../balcao/Icone'
import type { useAcoes } from '../balcao/useAcoes'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import {
  buscarMesas,
  buscarPessoas,
  criarCodigo,
  criarMesa,
  criarPessoa,
  darPalavraPasse,
  desligarTablet,
  ligarPessoa,
  mudarPessoa,
  porMesaAUso,
  type Pessoa,
} from './apiDefinicoes'
import CodigoDaMesa from './CodigoDaMesa'
import DadosParaEntrar from './DadosParaEntrar'
import EditarPessoa, { type DadosDaPessoa } from './EditarPessoa'
import Equipa from './Equipa'
import GerirMesa from './GerirMesa'
import MesasETablets from './MesasETablets'
import MinhaConta from './MinhaConta'
import NovaMesa from './NovaMesa'
import NovaPalavraPasse from './NovaPalavraPasse'
import { nomeDaPessoa } from './pessoas'
import financas from '../financas/Financas.module.css'
import separadores from '../stock/Stock.module.css'

type Props = {
  sessao: string
  acoes: ReturnType<typeof useAcoes>
  versao: number
  aoPerderSessao: () => void
  aoAvisar: (texto: string) => void
}

const SEPARADORES = {
  equipa: 'Equipa',
  mesas: 'Mesas e tablets',
  conta: 'A minha conta',
}

type Separador = keyof typeof SEPARADORES

type Aberta =
  | { gaveta: 'pessoa'; pessoa: Pessoa | null }
  | { gaveta: 'palavra-passe'; pessoa: Pessoa }
  | { gaveta: 'dados'; nome: string; email: string; senha: string }
  | { gaveta: 'nova mesa' }
  | { gaveta: 'gerir mesa'; numero: number }
  | { gaveta: 'codigo'; numero: number; codigo: string }

function Definicoes({
  sessao,
  acoes,
  versao,
  aoPerderSessao,
  aoAvisar,
}: Props) {
  const { aTratar, problema, tratar, esquecerProblema } = acoes
  const [separador, setSeparador] = useState<Separador>('equipa')
  const [aberta, setAberta] = useState<Aberta | null>(null)

  const buscar = useCallback(async () => {
    const [conta, pessoas, mesas] = await Promise.all([
      buscarConta(sessao),
      buscarPessoas(sessao),
      buscarMesas(sessao),
    ])
    return { conta, pessoas, mesas }
  }, [sessao])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao, versao)

  function abrir(nova: Aberta | null) {
    esquecerProblema()
    setAberta(nova)
  }

  async function gravar(
    chave: string,
    acao: () => Promise<unknown>,
    aviso: string,
    depois: Aberta | null = null,
  ) {
    const correuBem = await tratar(chave, acao)
    if (!correuBem) return
    setAberta(depois)
    aoAvisar(aviso)
  }

  const guardarPessoa = (id: number | null, novos: DadosDaPessoa) =>
    gravar(
      'gaveta',
      () =>
        id === null
          ? criarPessoa(sessao, novos)
          : mudarPessoa(sessao, id, { name: novos.name, role: novos.role }),
      id === null
        ? `${novos.name} já pode entrar com ${novos.email}.`
        : `${novos.name} ficou guardado.`,
      id === null
        ? {
            gaveta: 'dados',
            nome: novos.name,
            email: novos.email,
            senha: novos.password,
          }
        : null,
    )

  const ligar = (pessoa: Pessoa, ligada: boolean) =>
    gravar(
      `pessoa ${pessoa.id}`,
      () => ligarPessoa(sessao, pessoa.id, ligada),
      ligada
        ? `${nomeDaPessoa(pessoa)} já pode entrar, com a palavra-passe que tinha.`
        : `${nomeDaPessoa(pessoa)} já não entra.`,
    )

  const porAUso = (numero: number, emUso: boolean) =>
    gravar(
      `mesa ${numero}`,
      () => porMesaAUso(sessao, numero, emUso),
      emUso
        ? `A mesa ${numero} está de volta. Falta ligar o tablet.`
        : `A mesa ${numero} foi retirada.`,
    )

  const ligarTablet = (numero: number) =>
    tratar(`mesa ${numero}`, async () => {
      const codigo = await criarCodigo(sessao, numero)
      setAberta({ gaveta: 'codigo', numero, codigo })
    })

  const comum = {
    ocupado: aTratar.length > 0,
    problema,
    aoFechar: () => abrir(null),
  }

  return (
    <>
      <header className={financas.topo}>
        <h1>Definições</h1>
        {separador !== 'conta' && dados.fase === 'pronto' && (
          <button
            type="button"
            className={financas.nova}
            onClick={() =>
              abrir(
                separador === 'equipa'
                  ? { gaveta: 'pessoa', pessoa: null }
                  : { gaveta: 'nova mesa' },
              )
            }
          >
            <Icone nome="mais" />
            {separador === 'equipa' ? 'Nova pessoa' : 'Nova mesa'}
          </button>
        )}
      </header>

      <div className={separadores.separadores}>
        {Object.entries(SEPARADORES).map(([chave, nome]) => (
          <button
            key={chave}
            type="button"
            aria-pressed={separador === chave}
            onClick={() => setSeparador(chave as Separador)}
          >
            {nome}
          </button>
        ))}
      </div>

      {dados.fase !== 'pronto' && (
        <p>
          {dados.fase === 'erro'
            ? 'Não foi possível mostrar as definições. Continuamos a tentar.'
            : 'A carregar…'}
        </p>
      )}
      {dados.fase === 'pronto' && separador === 'equipa' && (
        <Equipa
          pessoas={dados.valor.pessoas}
          euSou={dados.valor.conta.email}
          ocupada={(id) => aTratar.includes(`pessoa ${id}`)}
          aoEditar={(pessoa) => abrir({ gaveta: 'pessoa', pessoa })}
          aoMudarPalavraPasse={(pessoa) =>
            abrir({ gaveta: 'palavra-passe', pessoa })
          }
          aoLigar={ligar}
        />
      )}
      {dados.fase === 'pronto' && separador === 'mesas' && (
        <MesasETablets
          mesas={dados.valor.mesas}
          ocupada={(numero) => aTratar.includes(`mesa ${numero}`)}
          aoLigarTablet={ligarTablet}
          aoGerir={(numero) => abrir({ gaveta: 'gerir mesa', numero })}
          aoPorAUso={porAUso}
        />
      )}
      {dados.fase === 'pronto' &&
        separador === 'conta' &&
        dados.valor.pessoas
          .filter(({ email }) => email === dados.valor.conta.email)
          .map((eu) => (
            <MinhaConta
              key={eu.id}
              sessao={sessao}
              eu={eu}
              aGuardarNome={aTratar.includes('nome')}
              aoGuardarNome={(nome) =>
                gravar(
                  'nome',
                  () => mudarPessoa(sessao, eu.id, { name: nome, role: eu.role }),
                  'O seu nome ficou guardado.',
                )
              }
              aoAvisar={aoAvisar}
              aoPerderSessao={aoPerderSessao}
            />
          ))}

      {aberta?.gaveta === 'pessoa' && (
        <EditarPessoa
          {...comum}
          pessoa={aberta.pessoa}
          aoGuardar={(novos) => guardarPessoa(aberta.pessoa?.id ?? null, novos)}
        />
      )}
      {aberta?.gaveta === 'palavra-passe' && (
        <NovaPalavraPasse
          {...comum}
          nome={nomeDaPessoa(aberta.pessoa)}
          aoGuardar={(nova) =>
            gravar(
              'gaveta',
              () => darPalavraPasse(sessao, aberta.pessoa.id, nova),
              `${nomeDaPessoa(aberta.pessoa)} tem uma palavra-passe nova.`,
              {
                gaveta: 'dados',
                nome: nomeDaPessoa(aberta.pessoa),
                email: aberta.pessoa.email,
                senha: nova,
              },
            )
          }
        />
      )}
      {aberta?.gaveta === 'dados' && (
        <DadosParaEntrar
          nome={aberta.nome}
          email={aberta.email}
          senha={aberta.senha}
          aoFechar={() => abrir(null)}
        />
      )}
      {aberta?.gaveta === 'nova mesa' && dados.fase === 'pronto' && (
        <NovaMesa
          {...comum}
          mesas={dados.valor.mesas}
          aoCriar={(numero) =>
            gravar(
              'gaveta',
              () => criarMesa(sessao, numero),
              `Mesa ${numero} criada. Falta ligar o tablet.`,
            )
          }
        />
      )}
      {aberta?.gaveta === 'gerir mesa' && (
        <GerirMesa
          {...comum}
          numero={aberta.numero}
          aoLigarOutro={() => ligarTablet(aberta.numero)}
          aoDesligar={() =>
            gravar(
              'gaveta',
              () => desligarTablet(sessao, aberta.numero),
              `O tablet da mesa ${aberta.numero} foi desligado.`,
            )
          }
          aoRetirar={() => porAUso(aberta.numero, false)}
        />
      )}
      {aberta?.gaveta === 'codigo' && (
        <CodigoDaMesa
          key={aberta.codigo}
          numero={aberta.numero}
          codigo={aberta.codigo}
          aoFechar={() => abrir(null)}
        />
      )}
    </>
  )
}

export default Definicoes
