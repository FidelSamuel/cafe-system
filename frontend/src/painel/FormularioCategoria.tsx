import { useState, type FormEvent } from 'react'
import type { CategoriaDoPainel, DadosDaCategoria } from './apiPainel'
import { explicarTraducao } from './traducao'
import estilos from './Categorias.module.css'

type Props = {
  categoria: CategoriaDoPainel | null
  ordem: number
  ocupado: boolean
  traduz: boolean
  aoGuardar: (dados: DadosDaCategoria) => void
  aoCancelar: () => void
}

function FormularioCategoria({
  categoria,
  ordem,
  ocupado,
  traduz,
  aoGuardar,
  aoCancelar,
}: Props) {
  const [pt, setPt] = useState(categoria?.name_pt ?? '')
  const [en, setEn] = useState(categoria?.name_en ?? '')
  const [es, setEs] = useState(categoria?.name_es ?? '')
  const inicio = {
    name_pt: categoria?.name_pt,
    name_en: categoria?.name_en,
    name_es: categoria?.name_es,
  }
  const explicar = (idioma: 'en' | 'es') =>
    explicarTraducao(
      idioma,
      ['name'],
      inicio,
      { name_pt: pt, name_en: en, name_es: es },
      categoria?.auto_translated ?? [],
      traduz,
    )
  const campos = [
    { nome: 'Português', exemplo: 'Doces', valor: pt, mudar: setPt, nota: null },
    {
      nome: 'Inglês',
      exemplo: 'Sweets',
      valor: en,
      mudar: setEn,
      nota: explicar('en'),
    },
    {
      nome: 'Espanhol',
      exemplo: 'Dulces',
      valor: es,
      mudar: setEs,
      nota: explicar('es'),
    },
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
        {campos.map(({ nome, exemplo, valor, mudar, nota }, posicao) => (
          <label key={nome}>
            {nome}
            <input
              aria-label={nome}
              autoFocus={posicao === 0}
              placeholder={exemplo}
              maxLength={60}
              value={valor}
              onChange={(evento) => mudar(evento.target.value)}
            />
            {nota && <span className={estilos.nota}>{nota}</span>}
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
