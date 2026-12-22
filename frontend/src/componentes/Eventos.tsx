import { useEffect, useRef, useState } from 'react'
import { buscarEventos, type Evento } from '../api'
import { useIdioma } from '../idioma'
import CartaoEvento from './CartaoEvento'
import estilos from './Eventos.module.css'

function Eventos() {
  const { textos } = useIdioma()
  const [eventos, setEventos] = useState<Evento[]>([])
  const lista = useRef<HTMLUListElement>(null)

  useEffect(() => {
    buscarEventos()
      .then(setEventos)
      .catch((erro) => console.error(erro))
  }, [])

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
      <ul ref={lista} className={estilos.lista}>
        {eventos.map((evento) => (
          <CartaoEvento key={evento.id} evento={evento} />
        ))}
      </ul>
    </section>
  )
}

export default Eventos
