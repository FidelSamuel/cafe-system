import { useState } from 'react'
import Gaveta from '../stock/Gaveta'
import CampoPalavraPasse from './CampoPalavraPasse'
import { MINIMO, sugerirPalavraPasse } from './palavraPasse'
import campos from '../stock/Campos.module.css'

type Props = {
  nome: string
  ocupado: boolean
  problema: string | null
  aoGuardar: (nova: string) => void
  aoFechar: () => void
}

function NovaPalavraPasse({
  nome,
  ocupado,
  problema,
  aoGuardar,
  aoFechar,
}: Props) {
  const [senha, setSenha] = useState(sugerirPalavraPasse)
  return (
    <Gaveta
      titulo={`Nova palavra-passe: ${nome}`}
      botao="Mudar a palavra-passe"
      pronto={senha.length >= MINIMO}
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={() => aoGuardar(senha)}
      aoFechar={aoFechar}
    >
      <p className={campos.ajuda}>
        A antiga deixa de servir, e quem estiver com a sessão aberta tem de
        entrar outra vez.
      </p>
      <CampoPalavraPasse para={`a ${nome}`} valor={senha} aoMudar={setSenha} />
    </Gaveta>
  )
}

export default NovaPalavraPasse
