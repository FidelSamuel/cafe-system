import { useState } from 'react'
import Gaveta from '../stock/Gaveta'
import { lerInteiro } from '../stock/medidas'
import type { MesaDoPainel } from './apiDefinicoes'
import campos from '../stock/Campos.module.css'

type Props = {
  mesas: MesaDoPainel[]
  ocupado: boolean
  problema: string | null
  aoCriar: (numero: number) => void
  aoFechar: () => void
}

function NovaMesa({ mesas, ocupado, problema, aoCriar, aoFechar }: Props) {
  const [escrito, setEscrito] = useState(() =>
    String(Math.max(0, ...mesas.map(({ number }) => number)) + 1),
  )
  const numero = lerInteiro(escrito)
  const repetida = mesas.find((mesa) => mesa.number === numero)
  const valido = numero !== null && numero >= 1 && numero <= 9999

  return (
    <Gaveta
      titulo="Nova mesa"
      botao={valido ? `Criar a mesa ${numero}` : 'Criar a mesa'}
      pronto={valido && repetida === undefined}
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={() => numero !== null && aoCriar(numero)}
      aoFechar={aoFechar}
    >
      <label className={campos.campo}>
        Número da mesa
        <input
          inputMode="numeric"
          aria-invalid={escrito !== '' && !valido}
          value={escrito}
          onFocus={(evento) => evento.target.select()}
          onChange={(evento) => setEscrito(evento.target.value)}
        />
      </label>
      {repetida && (
        <p className={campos.atencao}>
          {repetida.active
            ? `A mesa ${numero} já existe.`
            : `A mesa ${numero} foi retirada. Feche e toque em “Repor a mesa ${numero}”.`}
        </p>
      )}
      <p className={campos.ajuda}>
        É o número que o cliente vê e que aparece nos pedidos.
      </p>
    </Gaveta>
  )
}

export default NovaMesa
