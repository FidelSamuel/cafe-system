import { formatarPreco, numeroDoPedido } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import type { Envio } from '../useEnvio'
import { useToqueSeguro } from '../useToqueSeguro'
import estilos from './EstadoDoEnvio.module.css'

type Props = {
  envio: Exclude<Envio, { fase: 'parado' }>
  aoRepetir: () => void
  aoContinuar: () => void
  aoVerConta: () => void
}

function EstadoDoEnvio({ envio, aoRepetir, aoContinuar, aoVerConta }: Props) {
  const { idioma, textos } = useIdioma()
  const seguro = useToqueSeguro(envio.fase)
  const enviado = envio.fase === 'enviado'

  return (
    <div className={estilos.estado}>
      <div className={estilos.meio}>
        <div role="status" className={estilos.mensagem}>
          {enviado && (
            <svg
              className={estilos.certo}
              viewBox="0 0 24 24"
              aria-hidden="true"
            >
              <circle cx="12" cy="12" r="12" />
              <path d="M7 12.3l3.4 3.4L17 8.8" />
            </svg>
          )}
          <h3 className={estilos.titulo}>
            {envio.fase === 'enviado' && textos.pedidoEnviado}
            {envio.fase === 'a enviar' && textos.aEnviar}
            {envio.fase === 'sem ligação' && textos.aindaNaoConfirmado}
          </h3>
          {envio.fase === 'enviado' && <p>{textos.balcaoRecebeu}</p>}
          {envio.fase === 'sem ligação' && <p>{textos.aTentarDeNovo}</p>}
        </div>

        <div className={estilos.resumo}>
          {envio.fase === 'enviado' && (
            <p className={estilos.numero}>
              {textos.pedidoNumero(numeroDoPedido(envio.pedido.order_number))}
            </p>
          )}
          {envio.linhas.map((linha) => (
            <p key={linha.item.id}>
              {linha.quantidade} × {nomeNoIdioma(linha.item, idioma)}
            </p>
          ))}
          {envio.fase === 'enviado' && (
            <p className={estilos.total}>
              <span>{textos.total}</span>
              <span>{formatarPreco(envio.pedido.total, idioma)}</span>
            </p>
          )}
        </div>
      </div>

      {envio.fase !== 'a enviar' && (
        <div className={estilos.botoes}>
          <button
            type="button"
            className={estilos.botao}
            onClick={() => seguro(enviado ? aoContinuar : aoRepetir)}
          >
            {enviado ? textos.continuarMenu : textos.tentarAgora}
          </button>
          {enviado && (
            <button
              type="button"
              className={estilos.secundario}
              onClick={() => seguro(aoVerConta)}
            >
              {textos.verConta}
            </button>
          )}
        </div>
      )}
    </div>
  )
}

export default EstadoDoEnvio
