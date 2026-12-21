import estilos from './Cabecalho.module.css'

function Cabecalho() {
  return (
    <header className={estilos.cabecalho}>
      <svg className={estilos.logotipo} viewBox="0 0 100 100" aria-hidden="true">
        <circle cx="50" cy="50" r="48" className={estilos.disco} />
        <circle cx="50" cy="50" r="43" className={estilos.anel} />
        <text x="50" y="66" textAnchor="middle" className={estilos.letra}>
          S
        </text>
        <circle cx="50" cy="21" r="2.6" className={estilos.ponto} />
      </svg>
      <div>
        <p className={estilos.nome}>Cantinho Gourmet da Silvana</p>
        <p className={estilos.lema}>Doces e salgados</p>
      </div>
    </header>
  )
}

export default Cabecalho
