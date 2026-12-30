import { useCallback } from 'react'
import type { useAcoes } from '../balcao/useAcoes'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import {
  apagarEvento,
  buscarTodosOsEventos,
  guardarEvento,
  type DadosDoEvento,
  type EventoDoPainel,
} from './apiEventos'
import { proximaSemana } from './datas'
import FormularioEvento from './FormularioEvento'

type Props = {
  sessao: string
  // null: um evento novo. Com "copiar", o evento "id" serve só de modelo.
  id: number | null
  copiar: boolean
  traduz: boolean
  acoes: ReturnType<typeof useAcoes>
  aoPerderSessao: () => void
  aoAcabar: (aviso: string) => void
}

const VAZIO: DadosDoEvento = {
  title_pt: '',
  title_en: null,
  title_es: null,
  description_pt: null,
  description_en: null,
  description_es: null,
  event_date: '',
  event_time: null,
  image_url: null,
  published: true,
}

function preparar(evento: EventoDoPainel, copiar: boolean): DadosDoEvento {
  // A cópia é um evento novo. As traduções automáticas não se copiam: a API
  // não saberia que eram da máquina, e deixava de as atualizar.
  const texto = (coluna: 'title_en' | 'title_es' | 'description_en' | 'description_es') =>
    copiar && evento.auto_translated.includes(coluna) ? null : evento[coluna]
  return {
    title_pt: evento.title_pt,
    title_en: texto('title_en'),
    title_es: texto('title_es'),
    description_pt: evento.description_pt,
    description_en: texto('description_en'),
    description_es: texto('description_es'),
    event_date: copiar ? proximaSemana(evento.event_date) : evento.event_date,
    // "20:00:00" -> "20:00", que é o que o campo da hora escreve.
    event_time: evento.event_time?.slice(0, 5) ?? null,
    image_url: evento.image_url,
    published: evento.published,
  }
}

function EditarEvento({
  sessao,
  id,
  copiar,
  traduz,
  acoes,
  aoPerderSessao,
  aoAcabar,
}: Props) {
  const { aTratar, tratar } = acoes
  const buscar = useCallback(
    async () =>
      id === null
        ? null
        : (await buscarTodosOsEventos(sessao)).find((e) => e.id === id),
    [sessao, id],
  )
  const { dados } = useDadosComSessao(buscar, aoPerderSessao)

  if (dados.fase !== 'pronto') {
    return (
      <p>
        {dados.fase === 'erro'
          ? 'Não foi possível abrir este evento. Continuamos a tentar.'
          : 'A abrir o evento…'}
      </p>
    )
  }
  // null: é um evento novo. undefined: procurou-se e não está lá.
  const evento = dados.valor
  if (evento === undefined) {
    return (
      <p>
        Este evento já não existe. <a href="#/eventos">Voltar aos eventos</a>
      </p>
    )
  }

  async function guardar(novo: DadosDoEvento) {
    const correuBem = await tratar('evento', () =>
      guardarEvento(sessao, copiar ? null : id, novo),
    )
    if (correuBem) aoAcabar(`${novo.title_pt.trim()} ficou guardado.`)
  }

  async function apagar() {
    if (!evento) return
    const correuBem = await tratar('evento', () =>
      apagarEvento(sessao, evento.id),
    )
    if (correuBem) aoAcabar(`${evento.title_pt} foi apagado.`)
  }

  return (
    <FormularioEvento
      sessao={sessao}
      inicio={evento === null ? VAZIO : preparar(evento, copiar)}
      automaticas={evento === null || copiar ? [] : evento.auto_translated}
      traduz={traduz}
      existe={evento !== null && !copiar}
      aGuardar={aTratar.includes('evento')}
      aoGuardar={guardar}
      aoApagar={apagar}
      aoPerderSessao={aoPerderSessao}
    />
  )
}

export default EditarEvento
