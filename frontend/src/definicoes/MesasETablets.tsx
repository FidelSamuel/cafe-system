import Icone from '../balcao/Icone'
import type { MesaDoPainel } from './apiDefinicoes'
import estilos from './Definicoes.module.css'

type Props = {
  mesas: MesaDoPainel[]
  ocupada: (numero: number) => boolean
  aoLigarTablet: (numero: number) => void
  aoGerir: (numero: number) => void
  aoPorAUso: (numero: number, emUso: boolean) => void
}

function resumir(mesas: MesaDoPainel[]): string {
  const total = mesas.length === 1 ? '1 mesa' : `${mesas.length} mesas`
  const semTablet = mesas.filter(({ has_tablet }) => !has_tablet).length
  return semTablet === 0
    ? `${total}, todas com tablet`
    : `${total}, ${semTablet} sem tablet`
}

function MesasETablets({
  mesas,
  ocupada,
  aoLigarTablet,
  aoGerir,
  aoPorAUso,
}: Props) {
  const emUso = mesas.filter(({ active }) => active)
  const retiradas = mesas.filter(({ active }) => !active)

  return (
    <div className={estilos.lista}>
      <p className={estilos.nota}>
        {emUso.length === 0
          ? 'Ainda não há mesas. Crie a primeira.'
          : resumir(emUso)}
      </p>
      <ul className={estilos.mesas}>
        {emUso.map(({ number: numero, has_tablet }) => (
          <li key={numero} data-tablet={has_tablet}>
            <strong>Mesa {numero}</strong>
            <span>
              <Icone nome="tablet" tamanho={18} />
              {has_tablet ? 'Tem tablet' : 'Sem tablet'}
            </span>
            {has_tablet ? (
              <button
                type="button"
                aria-label={`Gerir a mesa ${numero}`}
                onClick={() => aoGerir(numero)}
              >
                Gerir
              </button>
            ) : (
              <>
                <button
                  type="button"
                  className={estilos.ligar}
                  aria-label={`Ligar um tablet à mesa ${numero}`}
                  disabled={ocupada(numero)}
                  onClick={() => aoLigarTablet(numero)}
                >
                  Ligar um tablet
                </button>
                <button
                  type="button"
                  className={estilos.retirar}
                  aria-label={`Retirar a mesa ${numero}`}
                  disabled={ocupada(numero)}
                  onClick={() => aoPorAUso(numero, false)}
                >
                  Retirar
                </button>
              </>
            )}
          </li>
        ))}
      </ul>
      {retiradas.length > 0 && (
        <>
          <h2>Mesas retiradas</h2>
          <div className={estilos.retiradas}>
            {retiradas.map(({ number: numero }) => (
              <button
                key={numero}
                type="button"
                disabled={ocupada(numero)}
                onClick={() => aoPorAUso(numero, true)}
              >
                Repor a mesa {numero}
              </button>
            ))}
          </div>
        </>
      )}
    </div>
  )
}

export default MesasETablets
