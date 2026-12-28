import { useRef, useState } from 'react'
import { buscarEventos } from '../api'
import { useIdioma } from '../idioma'
import { useDados } from '../useDados'
import CartaoEvento from './CartaoEvento'
import estilos from './Eventos.module.css'
import PaginaEventos from './PaginaEventos'

function Eventos() {
  const { textos } = useIdioma()
  const { dados } = useDados(buscarEventos)
  const eventos = dados.fase === 'pronto' ? dados.valor : []
  const [atual, setAtual] = useState(0)
  const [escolhido, setEscolhido] = useState<number | null>(null)
  const lista = useRef<HTMLUListElement>(null)

  function mover(direcao: 1 | -1) {
    const elemento = lista.current
    if (elemento === null) return

    const fim = elemento.scrollWidth - elemento.clientWidth
    const posicao = elemento.scrollLeft
    if (direcao === 1 && posicao >= fim - 1) {
      elemento.scrollTo({ left: 0 })
    } else if (direcao === -1 && posicao <= 1) {
      elemento.scrollTo({ left: fim })
    } else {
      elemento.scrollBy({ left: direcao * elemento.clientWidth * 0.6 })
    }
  }

  function atualizarAtual() {
    const elemento = lista.current
    if (elemento === null) return

    const fim = elemento.scrollWidth - elemento.clientWidth
    if (fim > 1 && elemento.scrollLeft >= fim - 1) {
      setAtual(eventos.length - 1)
      return
    }
    const passo = elemento.scrollWidth / eventos.length
    setAtual(Math.round(elemento.scrollLeft / passo))
  }

  if (eventos.length === 0) return null

  return (
    <section className={estilos.eventos} aria-labelledby="titulo-eventos">
      <div className={estilos.topo}>
        <h2 id="titulo-eventos" className={estilos.titulo}>
          {textos.proximosEventos}
        </h2>
        {eventos.length > 1 && (
          <div className={estilos.setas}>
            <button
              type="button"
              className={estilos.seta}
              aria-label={textos.eventoAnterior}
              onClick={() => mover(-1)}
            >
              ‹
            </button>
            <button
              type="button"
              className={estilos.seta}
              aria-label={textos.eventoSeguinte}
              onClick={() => mover(1)}
            >
              ›
            </button>
          </div>
        )}
      </div>
      <ul
        ref={lista}
        className={estilos.lista}
        onScroll={atualizarAtual}
      >
        {eventos.map((evento) => (
          <CartaoEvento
            key={evento.id}
            evento={evento}
            aoAbrir={() => setEscolhido(evento.id)}
          />
        ))}
      </ul>
      {eventos.length > 1 && (
        <div className={estilos.pontos} aria-hidden="true">
          {eventos.map((evento, indice) => (
            <span
              key={evento.id}
              className={indice === atual ? estilos.pontoAtual : estilos.ponto}
            />
          ))}
        </div>
      )}
      {escolhido !== null && (
        <PaginaEventos
          eventos={eventos}
          escolhido={escolhido}
          aoFechar={() => setEscolhido(null)}
        />
      )}
    </section>
  )
}

export default Eventos
