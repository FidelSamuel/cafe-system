import { useState, type FormEvent } from 'react'
import Icone from '../balcao/Icone'
import EventoCompleto from '../componentes/EventoCompleto'
import { formatarDiaDaSemana } from '../formatar'
import { IdiomaContext, type Idioma } from '../idioma'
import CamposDeIdioma from '../painel/CamposDeIdioma'
import { TITULO_DA_PREVISAO } from '../painel/itens'
import EscolherFoto from '../painel/EscolherFoto'
import { irParaEventos } from '../painel/useCaminho'
import { explicarTraducao } from '../painel/traducao'
import { useFoto } from '../painel/useFoto'
import { useSegurarSaida } from '../painel/useSegurarSaida'
import type { DadosDoEvento } from './apiEventos'
import { diasAte, escreverDistancia, hojeNoCafe } from './datas'
import { lerTextos } from './textos'
import formulario from '../painel/FormularioItem.module.css'
import estilos from './FormularioEvento.module.css'

type Props = {
  sessao: string
  inicio: DadosDoEvento
  automaticas: string[]
  traduz: boolean
  existe: boolean
  aGuardar: boolean
  aoGuardar: (dados: DadosDoEvento) => void
  aoApagar: () => void
  aoPerderSessao: () => void
}

type Pergunta = 'sair' | 'apagar' | null

function FormularioEvento({
  sessao,
  inicio: primeiro,
  automaticas,
  traduz,
  existe,
  aGuardar,
  aoGuardar,
  aoApagar,
  aoPerderSessao,
}: Props) {
  // Só se copia uma vez: as atualizações não apagam o que se está a escrever.
  const [inicio] = useState(primeiro)
  const [dados, setDados] = useState(inicio)
  const [idioma, setIdioma] = useState<Idioma>('pt')
  const [pergunta, setPergunta] = useState<Pergunta>(null)

  const mudar = (parte: Partial<DadosDoEvento>) =>
    setDados((antes) => ({ ...antes, ...parte }))
  const foto = useFoto(sessao, (image_url) => mudar({ image_url }), aoPerderSessao)

  const porGuardar = JSON.stringify(dados) !== JSON.stringify(inicio)
  useSegurarSaida(porGuardar, () => setPergunta('sair'))

  const temData = dados.event_date !== ''
  const passou = temData && diasAte(dados.event_date) < 0
  const completo = dados.title_pt.trim() !== '' && temData

  function sair() {
    if (porGuardar) setPergunta('sair')
    else irParaEventos()
  }

  function submeter(evento: FormEvent) {
    evento.preventDefault()
    if (!completo) return
    // A API quer null, e não um texto vazio, quando falta uma tradução.
    const limpar = (texto: string | null) => texto?.trim() || null
    aoGuardar({
      ...dados,
      title_en: limpar(dados.title_en),
      title_es: limpar(dados.title_es),
      description_pt: limpar(dados.description_pt),
      description_en: limpar(dados.description_en),
      description_es: limpar(dados.description_es),
    })
  }

  return (
    <form className={formulario.formulario} onSubmit={submeter}>
      <header className={formulario.topo}>
        <button
          type="button"
          className={formulario.voltar}
          aria-label="Voltar aos eventos"
          onClick={sair}
        >
          <Icone nome="voltar" />
        </button>
        <h1>{dados.title_pt.trim() || 'Novo evento'}</h1>
      </header>

      <div className={formulario.meio}>
        <div className={formulario.campos}>
          <CamposDeIdioma
            textos={lerTextos(dados)}
            aoMudar={(lingua, campo, valor) =>
              mudar({
                [`${campo === 'nome' ? 'title' : 'description'}_${lingua}`]:
                  valor,
              })
            }
            aoEscolher={setIdioma}
            explicar={(lingua) =>
              explicarTraducao(
                lingua,
                ['title', 'description'],
                inicio,
                dados,
                automaticas,
                traduz,
              )
            }
            traduz={traduz}
          />

          <div>
            <div className={formulario.lado}>
              <label className={estilos.dia}>
                Dia
                <input
                  type="date"
                  required
                  max="2100-12-31"
                  value={dados.event_date}
                  onChange={(evento) =>
                    mudar({ event_date: evento.target.value })
                  }
                />
              </label>
              <label className={estilos.hora}>
                Hora (se tiver)
                <input
                  type="time"
                  value={dados.event_time ?? ''}
                  onChange={(evento) =>
                    mudar({ event_time: evento.target.value || null })
                  }
                />
              </label>
            </div>
            {temData && (
              <p className={estilos.quando} data-passou={passou}>
                {formatarDiaDaSemana(dados.event_date, 'pt')},{' '}
                {escreverDistancia(dados.event_date)}.
                {passou && ' Os tablets já não mostram este evento.'}
              </p>
            )}
          </div>

          <label className={estilos.mostrar}>
            <span>
              <strong>Mostrar nos tablets</strong>
              Desligado, fica como rascunho e só se vê aqui.
            </span>
            <input
              type="checkbox"
              role="switch"
              checked={dados.published}
              onChange={(evento) => mudar({ published: evento.target.checked })}
            />
          </label>
        </div>

        <aside className={formulario.previsao}>
          <p>{TITULO_DA_PREVISAO[idioma]}</p>
          <IdiomaContext value={idioma}>
            <ul className={estilos.previsao} inert>
              <EventoCompleto
                key={dados.image_url}
                evento={{
                  ...dados,
                  title_pt: dados.title_pt.trim() || 'Nome do evento',
                  event_date: temData ? dados.event_date : hojeNoCafe(),
                }}
              />
            </ul>
          </IdiomaContext>
          <EscolherFoto
            foto={foto}
            temFoto={dados.image_url !== null}
            aoRemover={() => mudar({ image_url: null })}
          />
        </aside>
      </div>

      {pergunta === null ? (
        <footer className={formulario.fundo}>
          {existe && (
            <button
              type="button"
              className={formulario.retirar}
              disabled={aGuardar}
              onClick={() => setPergunta('apagar')}
            >
              <Icone nome="lixo" />
              Apagar
            </button>
          )}
          <button type="button" className={formulario.cancelar} onClick={sair}>
            Cancelar
          </button>
          <button
            type="submit"
            className={formulario.guardar}
            disabled={!completo || aGuardar || foto.aEnviar}
          >
            <Icone nome="certo" />
            {aGuardar ? 'A guardar…' : 'Guardar'}
          </button>
        </footer>
      ) : (
        <footer className={formulario.fundo} role="alert">
          <p>
            {pergunta === 'sair'
              ? 'Há mudanças por guardar.'
              : 'Apagar este evento? Não se pode recuperar.'}
          </p>
          <button type="button" onClick={() => setPergunta(null)}>
            {pergunta === 'sair' ? 'Continuar a editar' : 'Não apagar'}
          </button>
          <button
            type="button"
            className={formulario.perder}
            disabled={aGuardar}
            onClick={pergunta === 'sair' ? irParaEventos : aoApagar}
          >
            {pergunta === 'sair' ? 'Sair sem guardar' : 'Apagar'}
          </button>
        </footer>
      )}
    </form>
  )
}

export default FormularioEvento
