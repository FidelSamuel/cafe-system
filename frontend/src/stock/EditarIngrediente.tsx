import { useState } from 'react'
import type { DadosDoIngrediente, Ingrediente } from './apiStock'
import CampoQuantidade from './CampoQuantidade'
import Gaveta from './Gaveta'
import { lerQuantidade, paraEscrever, type Medida } from './medidas'
import estilos from './Campos.module.css'

type Props = {
  ingrediente: Ingrediente | null
  ocupado: boolean
  problema: string | null
  aoGuardar: (dados: DadosDoIngrediente) => void
  aoFechar: () => void
}

const MEDIDAS: { medida: Medida; nome: string }[] = [
  { medida: 'g', nome: 'Peso' },
  { medida: 'ml', nome: 'Líquido' },
  { medida: 'un', nome: 'Unidades' },
]

function EditarIngrediente({
  ingrediente,
  ocupado,
  problema,
  aoGuardar,
  aoFechar,
}: Props) {
  const [nome, setNome] = useState(ingrediente?.name ?? '')
  const [medida, setMedida] = useState<Medida>(ingrediente?.unit ?? 'g')
  const [escrita, setEscrita] = useState(() =>
    ingrediente === null || Number(ingrediente.min_stock) === 0
      ? { texto: '', grande: medida !== 'un' }
      : paraEscrever(Number(ingrediente.min_stock), ingrediente.unit),
  )
  const minimo = escrita.texto.trim() === '' ? 0 : lerQuantidade(escrita)

  function guardar() {
    if (minimo === null) return
    aoGuardar({
      name: nome.trim(),
      unit: medida,
      min_stock: minimo.toFixed(3),
    })
  }

  return (
    <Gaveta
      titulo={ingrediente === null ? 'Novo ingrediente' : 'Editar ingrediente'}
      botao="Guardar"
      pronto={nome.trim() !== '' && minimo !== null}
      ocupado={ocupado}
      problema={problema}
      aoConfirmar={guardar}
      aoFechar={aoFechar}
    >
      <label className={estilos.campo}>
        Nome
        <input
          placeholder="Farinha"
          maxLength={120}
          value={nome}
          onChange={(evento) => setNome(evento.target.value)}
        />
      </label>
      <div className={estilos.campo}>
        Como se mede?
        <div
          className={estilos.alternativas}
          role="group"
          aria-label="Como se mede?"
        >
          {MEDIDAS.map((opcao) => (
            <button
              key={opcao.medida}
              type="button"
              aria-pressed={medida === opcao.medida}
              onClick={() => {
                setMedida(opcao.medida)
                setEscrita({ texto: '', grande: opcao.medida !== 'un' })
              }}
            >
              {opcao.nome}
            </button>
          ))}
        </div>
      </div>
      <div className={estilos.campo}>
        Avisar quando houver só
        <CampoQuantidade
          nome="Avisar quando houver só"
          medida={medida}
          valor={escrita}
          aoMudar={setEscrita}
        />
        <p className={estilos.ajuda}>Se deixar vazio, nunca avisa.</p>
      </div>
      {ingrediente === null && (
        <p className={estilos.ajuda}>
          Começa a zero. A seguir, registe a compra ou conte o que já há.
        </p>
      )}
    </Gaveta>
  )
}

export default EditarIngrediente
