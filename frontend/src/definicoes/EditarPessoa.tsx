import { useState } from 'react'
import Gaveta from '../stock/Gaveta'
import type { Funcao, Pessoa } from './apiDefinicoes'
import CampoPalavraPasse from './CampoPalavraPasse'
import { MINIMO, sugerirPalavraPasse } from './palavraPasse'
import campos from '../stock/Campos.module.css'
import estilos from './Definicoes.module.css'

export type DadosDaPessoa = {
  name: string
  email: string
  role: Funcao
  password: string
}

type Props = {
  // null: uma pessoa nova.
  pessoa: Pessoa | null
  ocupado: boolean
  problema: string | null
  aoGuardar: (dados: DadosDaPessoa) => void
  aoFechar: () => void
}

const FUNCOES: { funcao: Funcao; nome: string; ajuda: string }[] = [
  {
    funcao: 'staff',
    nome: 'Balcão',
    ajuda:
      'Pedidos, contas das mesas, esgotados e fornadas. Não vê vendas, despesas nem custos.',
  },
  {
    funcao: 'admin',
    nome: 'Gere o café',
    ajuda: 'Tudo, incluindo as finanças e estas definições.',
  },
]

function EditarPessoa({
  pessoa,
  ocupado,
  problema,
  aoGuardar,
  aoFechar,
}: Props) {
  const [nome, setNome] = useState(pessoa?.name ?? '')
  const [email, setEmail] = useState(pessoa?.email ?? '')
  const [funcao, setFuncao] = useState<Funcao>(pessoa?.role ?? 'staff')
  const [senha, setSenha] = useState(sugerirPalavraPasse)

  const emailCerto = /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email.trim())
  const completo =
    nome.trim() !== '' &&
    (pessoa !== null || (emailCerto && senha.length >= MINIMO))

  return (
    <Gaveta
      titulo={pessoa === null ? 'Nova pessoa' : 'Editar pessoa'}
      botao={pessoa === null ? 'Criar a conta' : 'Guardar'}
      pronto={completo}
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={() =>
        aoGuardar({
          name: nome.trim(),
          email: email.trim(),
          role: funcao,
          password: senha,
        })
      }
      aoFechar={aoFechar}
    >
      <label className={campos.campo}>
        Nome
        <input
          autoComplete="off"
          maxLength={80}
          value={nome}
          onChange={(evento) => setNome(evento.target.value)}
        />
      </label>
      {pessoa === null && (
        <label className={campos.campo}>
          E-mail
          <input
            type="email"
            autoComplete="off"
            maxLength={254}
            value={email}
            onChange={(evento) => setEmail(evento.target.value)}
          />
        </label>
      )}
      <fieldset className={estilos.funcoes}>
        <legend>O que pode fazer?</legend>
        {FUNCOES.map((opcao) => (
          <label key={opcao.funcao}>
            <input
              type="radio"
              name="funcao"
              checked={funcao === opcao.funcao}
              onChange={() => setFuncao(opcao.funcao)}
            />
            <strong>{opcao.nome}</strong>
            {opcao.ajuda}
          </label>
        ))}
      </fieldset>
      {pessoa === null && (
        <CampoPalavraPasse
          para={nome.trim() === '' ? 'à pessoa' : `a ${nome.trim()}`}
          valor={senha}
          aoMudar={setSenha}
        />
      )}
    </Gaveta>
  )
}

export default EditarPessoa
