import Gaveta from '../stock/Gaveta'
import BotaoCopiar from './BotaoCopiar'
import campos from '../stock/Campos.module.css'
import estilos from './Definicoes.module.css'

type Props = {
  nome: string
  email: string
  senha: string
  aoFechar: () => void
}

// Só aqui se vê o que ficou mesmo guardado: a base de dados só tem o hash.
function DadosParaEntrar({ nome, email, senha, aoFechar }: Props) {
  return (
    <Gaveta
      titulo={`Para dar a ${nome}`}
      botao="Já apontei"
      pronto
      ocupado={false}
      problema={null}
      aoConfirmar={aoFechar}
      aoFechar={aoFechar}
    >
      <dl className={estilos.dadosParaEntrar}>
        <dt>E-mail</dt>
        <dd>{email}</dd>
        <dt>Palavra-passe</dt>
        <dd>{senha}</dd>
      </dl>
      <BotaoCopiar texto={senha} nome="Copiar a palavra-passe" />
      <p className={campos.atencao}>
        Aponte agora: ao fechar, a palavra-passe não volta a aparecer. Se se
        perder, dê outra em “Palavra-passe”.
      </p>
    </Gaveta>
  )
}

export default DadosParaEntrar
