import { useState, type FormEvent } from 'react'
import { ErroDaApi } from '../api'
import { sessaoTerminou } from '../balcao/useBalcao'
import { mudarMinhaPalavraPasse, type Pessoa } from './apiDefinicoes'
import { MINIMO } from './palavraPasse'
import campos from '../stock/Campos.module.css'
import estilos from './Definicoes.module.css'

type Props = {
  sessao: string
  eu: Pessoa
  aGuardarNome: boolean
  aoGuardarNome: (nome: string) => void
  aoAvisar: (texto: string) => void
  aoPerderSessao: () => void
}

function explicar(erro: unknown): string {
  if (erro instanceof ErroDaApi) {
    if (erro.estado === 403) return 'A palavra-passe de agora não está certa.'
    if (erro.estado === 409) return 'A nova tem de ser diferente da de agora.'
    if (erro.estado === 429) {
      return 'Demasiadas tentativas. Espere uns minutos e tente de novo.'
    }
  }
  return 'Não foi possível mudar. Verifique a ligação e tente de novo.'
}

function MinhaConta({
  sessao,
  eu,
  aGuardarNome,
  aoGuardarNome,
  aoAvisar,
  aoPerderSessao,
}: Props) {
  const [nome, setNome] = useState(eu.name ?? '')
  const [atual, setAtual] = useState('')
  const [nova, setNova] = useState('')
  const [repetida, setRepetida] = useState('')
  const [aMudar, setAMudar] = useState(false)
  const [problema, setProblema] = useState<string | null>(null)

  const curta = nova !== '' && nova.length < MINIMO
  const diferentes = repetida !== '' && repetida !== nova
  const completa =
    atual !== '' && nova.length >= MINIMO && repetida === nova

  function guardarNome(evento: FormEvent) {
    evento.preventDefault()
    aoGuardarNome(nome.trim())
  }

  async function mudar(evento: FormEvent) {
    evento.preventDefault()
    setAMudar(true)
    setProblema(null)
    try {
      await mudarMinhaPalavraPasse(sessao, atual, nova)
      setAtual('')
      setNova('')
      setRepetida('')
      aoAvisar('Palavra-passe mudada. Os outros aparelhos têm de entrar de novo.')
    } catch (erro) {
      if (sessaoTerminou(erro)) {
        aoPerderSessao()
        return
      }
      setProblema(explicar(erro))
    }
    setAMudar(false)
  }

  return (
    <div className={estilos.conta}>
      <form onSubmit={guardarNome}>
        <h2>O seu nome</h2>
        <p className={campos.ajuda}>Entra com {eu.email}</p>
        <label className={campos.campo}>
          Nome
          <input
            autoComplete="name"
            maxLength={80}
            value={nome}
            onChange={(evento) => setNome(evento.target.value)}
          />
        </label>
        <button
          type="submit"
          disabled={
            aGuardarNome || nome.trim() === '' || nome.trim() === eu.name
          }
        >
          Guardar o nome
        </button>
      </form>

      <form onSubmit={mudar}>
        <h2>Mudar a palavra-passe</h2>
        {/* Escondido, para o gestor de palavras-passe saber de que conta é. */}
        <input
          type="email"
          autoComplete="username"
          value={eu.email}
          readOnly
          hidden
        />
        <label className={campos.campo}>
          A de agora
          <input
            type="password"
            autoComplete="current-password"
            value={atual}
            onChange={(evento) => setAtual(evento.target.value)}
          />
        </label>
        <label className={campos.campo}>
          A nova
          <input
            type="password"
            autoComplete="new-password"
            maxLength={128}
            aria-invalid={curta}
            value={nova}
            onChange={(evento) => setNova(evento.target.value)}
          />
        </label>
        <p className={campos.ajuda}>
          {MINIMO} letras ou mais. Quatro palavras ao acaso são uma boa escolha.
        </p>
        <label className={campos.campo}>
          A nova outra vez
          <input
            type="password"
            autoComplete="new-password"
            maxLength={128}
            aria-invalid={diferentes}
            value={repetida}
            onChange={(evento) => setRepetida(evento.target.value)}
          />
        </label>
        {diferentes && (
          <p className={estilos.erro}>As duas novas não são iguais.</p>
        )}
        {problema && (
          <p className={estilos.erro} role="alert">
            {problema}
          </p>
        )}
        <button type="submit" disabled={!completa || aMudar}>
          {aMudar ? 'A mudar…' : 'Mudar a palavra-passe'}
        </button>
      </form>
    </div>
  )
}

export default MinhaConta
