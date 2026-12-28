import { createContext, use } from 'react'

export type Idioma = 'pt' | 'en' | 'es'

export const LOCALIDADES: Record<Idioma, string> = {
  pt: 'pt-PT',
  en: 'en-GB',
  es: 'es-ES',
}

const pt = {
  lema: 'Doces e salgados',
  idioma: 'Idioma',
  menu: 'Menu',
  procurar: 'Procurar no menu',
  categorias: 'Categorias',
  tudo: 'Tudo',
  contem: 'Contém',
  outros: 'Outros',
  aCarregar: 'A carregar o menu…',
  erro: 'Não foi possível carregar o menu. Por favor, chame um empregado.',
  menuVazio: 'O menu está vazio de momento.',
  nadaEncontrado: 'Nenhum item encontrado.',
  verTudo: 'Ver o menu todo',
  proximosEventos: 'Próximos eventos',
  eventoAnterior: 'Evento anterior',
  eventoSeguinte: 'Próximo evento',
  voltar: 'Voltar ao menu',
  alergenios: 'Alergénios',
  semAlergenios: 'Sem informação. Pergunte ao empregado antes de pedir.',
  algumaNota: 'Alguma observação?',
  exemploNota: 'Por exemplo: sem açúcar em cima',
  adicionarNota: 'Adicionar observação',
  adicionar: 'Adicionar ao pedido',
  atualizar: 'Atualizar o pedido',
  adicionado: (nome: string) => `${nome} no seu pedido`,
  menosUm: 'Menos um',
  maisUm: 'Mais um',
  verPedido: 'Ver pedido',
  itens: (n: number) => (n === 1 ? '1 item' : `${n} itens`),
  oSeuPedido: 'O seu pedido',
  fechar: 'Fechar',
  pedidoVazio: 'Ainda não escolheu nada. Toque no + de um item do menu.',
  retirado: (nome: string) => `${nome}: retirado`,
  desfazer: 'Desfazer',
  totalDoPedido: 'Total deste pedido',
}

export type Textos = typeof pt

export const TEXTOS: Record<Idioma, Textos> = {
  pt,
  en: {
    lema: 'Sweets and savouries',
    idioma: 'Language',
    menu: 'Menu',
    procurar: 'Search the menu',
    categorias: 'Categories',
    tudo: 'All',
    contem: 'Contains',
    outros: 'Other',
    aCarregar: 'Loading the menu…',
    erro: 'The menu could not be loaded. Please call a member of staff.',
    menuVazio: 'The menu is empty at the moment.',
    nadaEncontrado: 'No items found.',
    verTudo: 'See the full menu',
    proximosEventos: 'Upcoming events',
    eventoAnterior: 'Previous event',
    eventoSeguinte: 'Next event',
    voltar: 'Back to the menu',
    alergenios: 'Allergens',
    semAlergenios: 'No information. Please ask a member of staff before ordering.',
    algumaNota: 'Any special requests?',
    exemploNota: 'For example: no sugar on top',
    adicionarNota: 'Add a note',
    adicionar: 'Add to order',
    atualizar: 'Update order',
    adicionado: (nome) => `${nome} is in your order`,
    menosUm: 'One less',
    maisUm: 'One more',
    verPedido: 'See order',
    itens: (n) => (n === 1 ? '1 item' : `${n} items`),
    oSeuPedido: 'Your order',
    fechar: 'Close',
    pedidoVazio: 'Nothing chosen yet. Tap the + on a menu item.',
    retirado: (nome) => `${nome}: removed`,
    desfazer: 'Undo',
    totalDoPedido: 'Total for this order',
  },
  es: {
    lema: 'Dulces y salados',
    idioma: 'Idioma',
    menu: 'Carta',
    procurar: 'Buscar en la carta',
    categorias: 'Categorías',
    tudo: 'Todo',
    contem: 'Contiene',
    outros: 'Otros',
    aCarregar: 'Cargando la carta…',
    erro: 'No se ha podido cargar la carta. Por favor, llame a un camarero.',
    menuVazio: 'La carta está vacía en este momento.',
    nadaEncontrado: 'No se ha encontrado ningún producto.',
    verTudo: 'Ver toda la carta',
    proximosEventos: 'Próximos eventos',
    eventoAnterior: 'Evento anterior',
    eventoSeguinte: 'Evento siguiente',
    voltar: 'Volver a la carta',
    alergenios: 'Alérgenos',
    semAlergenios: 'Sin información. Pregunte al camarero antes de pedir.',
    algumaNota: '¿Alguna observación?',
    exemploNota: 'Por ejemplo: sin azúcar por encima',
    adicionarNota: 'Añadir una observación',
    adicionar: 'Añadir al pedido',
    atualizar: 'Actualizar el pedido',
    adicionado: (nome) => `${nome}: en su pedido`,
    menosUm: 'Uno menos',
    maisUm: 'Uno más',
    verPedido: 'Ver pedido',
    itens: (n) => (n === 1 ? '1 producto' : `${n} productos`),
    oSeuPedido: 'Su pedido',
    fechar: 'Cerrar',
    pedidoVazio: 'Todavía no ha elegido nada. Toque el + de un producto de la carta.',
    retirado: (nome) => `${nome}: retirado`,
    desfazer: 'Deshacer',
    totalDoPedido: 'Total de este pedido',
  },
}

export const IdiomaContext = createContext<Idioma>('pt')

export function useIdioma() {
  const idioma = use(IdiomaContext)
  return { idioma, textos: TEXTOS[idioma] }
}

type ComNome = { name_pt: string; name_en: string | null; name_es: string | null }

export function nomeNoIdioma(registo: ComNome, idioma: Idioma): string {
  return registo[`name_${idioma}`] || registo.name_pt
}
