import { useState, type FormEvent } from 'react'
import type { CategoriaDoPainel, DadosDaCategoria } from './apiPainel'
import estilos from './Categorias.module.css'

type Props = {
  categoria: CategoriaDoPainel | null
  ordem: number
  ocupado: boolean
  aoGuardar: (dados: DadosDaCategoria) => void
  aoCancelar: () => void
}

function FormularioCategoria({
  categoria,
  ordem,
  ocupado,
  aoGuardar,
  aoCancelar,
}: Props) {
  const [pt, setPt] = useState(categoria?.name_pt ?? '')
  const [en, setEn] = useState(categoria?.name_en ?? '')
  const [es, setEs] = useState(categoria?.name_es ?? '')
  const campos = [
    { nome: 'Português', exemplo: 'Doces', valor: pt, mudar: setPt },
    { nome: 'Inglês', exemplo: 'Sweets', valor: en, mudar: setEn },
    { nome: 'Espanhol', exemplo: 'Dulces', valor: es, mudar: setEs },
  ]

  function submeter(evento: FormEvent) {
    evento.preventDefault()
    aoGuardar({
      name_pt: pt.trim(),
      name_en: en.trim() || null,
      name_es: es.trim() || null,
      sort_order: ordem,
    })
  }

  return (
    <form className={estilos.aberto} onSubmit={submeter}>
      <div className={estilos.campos}>
        {campos.map(({ nome, exemplo, valor, mudar }, posicao) => (
          <label key={nome}>
            {nome}
            <input
              autoFocus={posicao === 0}
              placeholder={exemplo}
              maxLength={60}
              value={valor}
              onChange={(evento) => mudar(evento.target.value)}
            />
          </label>
        ))}
      </div>
      <div className={estilos.botoes}>
        <button type="button" onClick={aoCancelar}>
          Cancelar
        </button>
        <button
          type="submit"
          className={estilos.guardar}
          disabled={pt.trim() === '' || ocupado}
        >
          Guardar
        </button>
      </div>
    </form>
  )
}

export default FormularioCategoria
