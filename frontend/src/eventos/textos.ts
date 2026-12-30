import type { Idioma } from '../idioma'
import type { TextosDoFormulario } from '../painel/CamposDeIdioma'
import { faltaTraduzir } from '../painel/itens'
import type { DadosDoEvento } from './apiEventos'

// Os campos da API para uma língua, a partir de um só código.
export function lerTextos(evento: DadosDoEvento): TextosDoFormulario {
  const ler = (idioma: Idioma) => ({
    nome: evento[`title_${idioma}`] ?? '',
    descricao: evento[`description_${idioma}`] ?? '',
  })
  return { pt: ler('pt'), en: ler('en'), es: ler('es') }
}

export function listarFaltas(evento: DadosDoEvento): string[] {
  const comoItem = {
    ...evento,
    name_en: evento.title_en,
    name_es: evento.title_es,
  }
  return [
    faltaTraduzir(comoItem, 'en') && 'inglês',
    faltaTraduzir(comoItem, 'es') && 'espanhol',
    evento.image_url === null && 'foto',
  ].filter((falta) => falta !== false)
}
