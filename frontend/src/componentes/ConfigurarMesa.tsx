import { useState, type FormEvent } from 'react'
import { buscarConta, ErroDaApi } from '../api'
import { useIdioma } from '../idioma'
import estilos from './ConfigurarMesa.module.css'

type Props = {
  aoConfigurar: (codigo: string) => void
}

function ConfigurarMesa({ aoConfigurar }: Props) {
  const { textos } = useIdioma()
  const [codigo, setCodigo] = useState('')
  const [aVerificar, setAVerificar] = useState(false)
  const [problema, setProblema] = useState<string | null>(null)

  async function verificar(evento: FormEvent) {
    evento.preventDefault()
    setAVerificar(true)
    setProblema(null)
    try {
      await buscarConta(codigo.trim())
      aoConfigurar(codigo.trim())
    } catch (erro) {
      const recusado = erro instanceof ErroDaApi && erro.estado === 401
      setProblema(recusado ? textos.codigoErrado : textos.semLigacao)
      setAVerificar(false)
    }
  }

  return (
    <main className={estilos.pagina}>
      <form className={estilos.formulario} onSubmit={verificar}>
        <h1>{textos.configurarMesa}</h1>
        <p>{textos.configurarAjuda}</p>
        <label className={estilos.rotulo} htmlFor="codigo-da-mesa">
          {textos.codigoDaMesa}
        </label>
        <input
          id="codigo-da-mesa"
          className={estilos.campo}
          type="password"
          autoComplete="off"
          required
          value={codigo}
          onChange={(evento) => setCodigo(evento.target.value)}
        />
        {problema && (
          <p className={estilos.problema} role="alert">
            {problema}
          </p>
        )}
        <button
          type="submit"
          className={estilos.botao}
          disabled={aVerificar || codigo.trim() === ''}
        >
          {textos.guardarMesa}
        </button>
      </form>
    </main>
  )
}

export default ConfigurarMesa
