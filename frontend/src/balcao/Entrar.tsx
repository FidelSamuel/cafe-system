import { useState, type FormEvent } from 'react'
import { ErroDaApi } from '../api'
import Logotipo from '../componentes/Logotipo'
import { entrar } from './apiBalcao'
import estilos from './Entrar.module.css'

type Props = {
  titulo: string
  terminou: boolean
  aoEntrar: (sessao: string) => void
}

function explicar(erro: unknown): string {
  // 500 ou mais: o site respondeu, mas a API atrás dele está parada.
  if (!(erro instanceof ErroDaApi) || erro.estado >= 500) {
    return 'Sem ligação ao café. Verifique o wifi e tente de novo.'
  }
  if (erro.estado === 401) return 'O e-mail ou a palavra-passe não estão certos.'
  if (erro.estado === 429) {
    const minutos = Math.ceil((erro.esperar ?? 60) / 60)
    const espera = minutos === 1 ? '1 minuto' : `${minutos} minutos`
    return `Demasiadas tentativas. Espere ${espera} e tente de novo.`
  }
  return 'Não foi possível entrar. Tente de novo daqui a pouco.'
}

function Entrar({ titulo, terminou, aoEntrar }: Props) {
  const [email, setEmail] = useState('')
  const [senha, setSenha] = useState('')
  const [aVista, setAVista] = useState(false)
  const [aEntrar, setAEntrar] = useState(false)
  const [problema, setProblema] = useState<string | null>(null)

  async function submeter(evento: FormEvent) {
    evento.preventDefault()
    setAEntrar(true)
    setProblema(null)
    try {
      const { token } = await entrar(email.trim(), senha)
      aoEntrar(token)
    } catch (erro) {
      setProblema(explicar(erro))
      setAEntrar(false)
    }
  }

  return (
    <main className={estilos.pagina}>
      <form className={estilos.formulario} onSubmit={submeter}>
        <Logotipo />
        <h1>{titulo}</h1>
        {terminou && <p>A sessão terminou. Entre outra vez para continuar.</p>}
        <label className={estilos.grupo}>
          E-mail
          <input
            type="email"
            autoComplete="username"
            required
            value={email}
            onChange={(evento) => setEmail(evento.target.value)}
          />
        </label>
        <label className={estilos.grupo}>
          Palavra-passe
          <input
            type={aVista ? 'text' : 'password'}
            autoCapitalize="none"
            spellCheck={false}
            autoComplete="current-password"
            required
            value={senha}
            onChange={(evento) => setSenha(evento.target.value)}
          />
        </label>
        <label className={estilos.mostrar}>
          <input
            type="checkbox"
            checked={aVista}
            onChange={(evento) => setAVista(evento.target.checked)}
          />
          Mostrar a palavra-passe
        </label>
        {problema && (
          <p className={estilos.problema} role="alert">
            {problema}
          </p>
        )}
        <button type="submit" disabled={aEntrar}>
          {aEntrar ? 'A entrar…' : 'Entrar'}
        </button>
      </form>
    </main>
  )
}

export default Entrar
