import { useState } from 'react'
import CampoQuantidade from './CampoQuantidade'
import Gaveta from './Gaveta'
import {
  escreverQuantidade,
  lerInteiro,
  lerQuantidade,
  type Medida,
} from './medidas'
import estilos from './Campos.module.css'

type Props = {
  nome: string
  medida: Medida
  atual: number
  soInteiros: boolean
  ocupado: boolean
  problema: string | null
  aoContar: (contado: number) => void
  aoFechar: () => void
}

function comparar(diferenca: number, medida: Medida): string {
  if (diferenca === 0) return 'Bate certo'
  const quanto = escreverQuantidade(Math.abs(diferenca), medida)
  return diferenca > 0 ? `Há mais ${quanto}` : `Faltam ${quanto}`
}

// As contas do sistema nunca batem certo para sempre: há o que cai ao chão e o que
// se esquece de registar. Contar acerta o número e deixa escrita a diferença.
function Contagem({
  nome,
  medida,
  atual,
  soInteiros,
  ocupado,
  problema,
  aoContar,
  aoFechar,
}: Props) {
  const [escrita, setEscrita] = useState({
    texto: '',
    grande: medida !== 'un' && Math.abs(atual) >= 1000,
  })
  const contado = soInteiros
    ? lerInteiro(escrita.texto)
    : lerQuantidade(escrita)

  return (
    <Gaveta
      titulo={`Contar: ${nome}`}
      botao="Guardar a contagem"
      pronto={contado !== null}
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={() => contado !== null && aoContar(contado)}
      aoFechar={aoFechar}
    >
      <div className={estilos.campo}>
        Quanto há agora?
        <CampoQuantidade
          nome="Quanto há agora?"
          medida={medida}
          valor={escrita}
          aoMudar={setEscrita}
        />
      </div>
      <dl className={estilos.contas}>
        <div>
          <dt>O sistema dizia</dt>
          <dd>{escreverQuantidade(atual, medida)}</dd>
        </div>
        {contado !== null && (
          <div>
            <dt>Diferença</dt>
            <dd>{comparar(contado - atual, medida)}</dd>
          </div>
        )}
      </dl>
    </Gaveta>
  )
}

export default Contagem
