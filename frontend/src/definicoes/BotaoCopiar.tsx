import { useState } from 'react'
import Icone from '../balcao/Icone'
import estilos from './Definicoes.module.css'

type Props = { texto: string; nome: string }

function BotaoCopiar({ texto, nome }: Props) {
  const [estado, setEstado] = useState<'parado' | 'copiado' | 'falhou'>(
    'parado',
  )

  async function copiar() {
    try {
      await navigator.clipboard.writeText(texto)
      setEstado('copiado')
    } catch {
      // Sem HTTPS, ou sem autorização, o navegador não deixa.
      setEstado('falhou')
    }
  }

  return (
    <button type="button" className={estilos.secundario} onClick={copiar}>
      <Icone nome={estado === 'copiado' ? 'certo' : 'copiar'} tamanho={20} />
      <span aria-live="polite">
        {estado === 'parado' && nome}
        {estado === 'copiado' && 'Copiado'}
        {estado === 'falhou' && 'Não deu. Copie à mão'}
      </span>
    </button>
  )
}

export default BotaoCopiar
