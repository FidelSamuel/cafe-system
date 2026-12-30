import type { Pessoa } from './apiDefinicoes'
import { nomeDaPessoa } from './pessoas'
import estilos from './Definicoes.module.css'

type Props = {
  pessoas: Pessoa[]
  euSou: string
  ocupada: (id: number) => boolean
  aoEditar: (pessoa: Pessoa) => void
  aoMudarPalavraPasse: (pessoa: Pessoa) => void
  aoLigar: (pessoa: Pessoa, ligada: boolean) => void
}

function Equipa({
  pessoas,
  euSou,
  ocupada,
  aoEditar,
  aoMudarPalavraPasse,
  aoLigar,
}: Props) {
  const ligadas = pessoas.filter(({ active }) => active)
  const desligadas = pessoas.filter(({ active }) => !active)

  function mostrar(pessoa: Pessoa) {
    const nome = nomeDaPessoa(pessoa)
    return (
      <li key={pessoa.id} className={estilos.pessoa} data-ligada={pessoa.active}>
        <span className={estilos.inicial} aria-hidden="true">
          {nome.charAt(0).toUpperCase()}
        </span>
        <div className={estilos.quem}>
          <strong>{nome}</strong>
          {pessoa.name !== null && <span>{pessoa.email}</span>}
        </div>
        {pessoa.active && (
          <span className={estilos.funcao} data-funcao={pessoa.role}>
            {pessoa.role === 'admin' ? 'Gere o café' : 'Balcão'}
          </span>
        )}
        <div className={estilos.acoes}>
          {pessoa.email === euSou ? (
            <p>É você</p>
          ) : pessoa.active ? (
            <>
              <button
                type="button"
                aria-label={`Editar ${nome}`}
                onClick={() => aoEditar(pessoa)}
              >
                Editar
              </button>
              <button
                type="button"
                aria-label={`Nova palavra-passe para ${nome}`}
                onClick={() => aoMudarPalavraPasse(pessoa)}
              >
                Palavra-passe
              </button>
              <button
                type="button"
                className={estilos.desligar}
                aria-label={`Desligar ${nome}`}
                disabled={ocupada(pessoa.id)}
                onClick={() => aoLigar(pessoa, false)}
              >
                Desligar
              </button>
            </>
          ) : (
            <button
              type="button"
              aria-label={`Voltar a ligar ${nome}`}
              disabled={ocupada(pessoa.id)}
              onClick={() => aoLigar(pessoa, true)}
            >
              Voltar a ligar
            </button>
          )}
        </div>
      </li>
    )
  }

  return (
    <div className={estilos.lista}>
      <ul>{ligadas.map(mostrar)}</ul>
      <p className={estilos.nota}>
        Desligar uma pessoa fecha-lhe a sessão na hora. O que ela registou fica
        guardado.
      </p>
      {desligadas.length > 0 && (
        <>
          <h2>Já não entram</h2>
          <ul>{desligadas.map(mostrar)}</ul>
        </>
      )}
    </div>
  )
}

export default Equipa
