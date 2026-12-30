import Icone from '../balcao/Icone'
import type { Idioma } from '../idioma'
import estilos from './FormularioItem.module.css'

export type TextosDoFormulario = Record<
  Idioma,
  { nome: string; descricao: string }
>

type Props = {
  textos: TextosDoFormulario
  aoMudar: (
    idioma: Idioma,
    campo: 'nome' | 'descricao',
    valor: string,
  ) => void
  aoEscolher: (idioma: Idioma) => void
  explicar: (idioma: 'en' | 'es') => string | null
  // Com a tradução automática ligada, um campo vazio não é um problema.
  traduz: boolean
}

const IDIOMAS: { codigo: Idioma; nome: string; pedido: string }[] = [
  { codigo: 'pt', nome: 'Português', pedido: 'em português' },
  { codigo: 'en', nome: 'Inglês', pedido: 'em inglês' },
  { codigo: 'es', nome: 'Espanhol', pedido: 'em espanhol' },
]

// O nome e a descrição nas três línguas, para os itens e para os eventos.
function CamposDeIdioma({
  textos,
  aoMudar,
  aoEscolher,
  explicar,
  traduz,
}: Props) {
  return (
    <div className={estilos.idiomas}>
      {IDIOMAS.map(({ codigo, nome, pedido }) => {
        const texto = textos[codigo]
        // Uma descrição só faz falta noutra língua se existir em português.
        const vazio =
          texto.nome.trim() === '' ||
          (textos.pt.descricao.trim() !== '' &&
            texto.descricao.trim() === '')
        const falta = vazio && (codigo === 'pt' || !traduz)
        const nota = codigo === 'pt' ? null : explicar(codigo)
        return (
          <fieldset
            key={codigo}
            data-falta={falta}
            onFocus={() => aoEscolher(codigo)}
          >
            <legend>
              {nome}
              {(falta || !vazio) && (
                <Icone nome={falta ? 'alerta' : 'certo'} tamanho={18} />
              )}
            </legend>
            <input
              aria-label={`Nome ${pedido}`}
              placeholder={`Nome ${pedido}`}
              maxLength={120}
              required={codigo === 'pt'}
              value={texto.nome}
              onChange={(evento) =>
                aoMudar(codigo, 'nome', evento.target.value)
              }
            />
            <textarea
              aria-label={`Descrição ${pedido}`}
              placeholder={`Descrição ${pedido}`}
              maxLength={1000}
              rows={4}
              value={texto.descricao}
              onChange={(evento) =>
                aoMudar(codigo, 'descricao', evento.target.value)
              }
            />
            {nota && <p className={estilos.nota}>{nota}</p>}
          </fieldset>
        )
      })}
    </div>
  )
}

export default CamposDeIdioma
