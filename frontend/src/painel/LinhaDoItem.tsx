import { useState, type FormEvent } from 'react'
import Icone from '../balcao/Icone'
import Foto from '../componentes/Foto'
import { formatarPreco } from '../formatar'
import { escreverProntas } from '../stock/medidas'
import type { ItemDoPainel } from './apiPainel'
import { escreverPreco, lerPreco, listarFaltas } from './itens'
import estilos from './LinhaDoItem.module.css'

type Props = {
  item: ItemDoPainel
  categoria: string
  retirado: boolean
  ocupado: boolean
  aoMudarPreco: (preco: string) => Promise<boolean>
  aoMudarVenda: () => void
  aoRepor: () => void
}

function LinhaDoItem({
  item,
  categoria,
  retirado,
  ocupado,
  aoMudarPreco,
  aoMudarVenda,
  aoRepor,
}: Props) {
  // null: o preço está só a ser mostrado. Texto: está a ser editado.
  const [preco, setPreco] = useState<string | null>(null)
  const novoPreco = preco === null ? null : lerPreco(preco)
  const faltas = listarFaltas(item)
  const estado = !item.available
    ? 'Esgotado'
    : item.missing_recipe
      ? 'Escondido'
      : 'À venda'

  async function guardarPreco(evento: FormEvent) {
    evento.preventDefault()
    if (novoPreco !== null && (await aoMudarPreco(novoPreco))) setPreco(null)
  }

  return (
    <li className={estilos.linha}>
      <span className={estilos.foto}>
        <Foto
          key={item.image_url}
          endereco={item.image_url}
          nome={item.name_pt}
        />
      </span>
      <div className={estilos.nome}>
        <strong>{item.name_pt}</strong>
        <span>
          {categoria}
          {item.stock_mode === 'batch' &&
            ` · ${escreverProntas(item.stock_quantity)}`}
        </span>
      </div>

      {retirado ? (
        <button
          type="button"
          className={estilos.editar}
          aria-label={`Repor ${item.name_pt}`}
          disabled={ocupado}
          onClick={aoRepor}
        >
          Repor no menu
        </button>
      ) : (
        <>
          {faltas.length > 0 && (
            <span className={estilos.falta}>
              <Icone nome="alerta" tamanho={16} />
              Falta {faltas.join(', ')}
            </span>
          )}
          {preco === null ? (
            <button
              type="button"
              className={estilos.preco}
              aria-label={`Mudar o preço de ${item.name_pt}: ${formatarPreco(item.price, 'pt')}`}
              onClick={() => setPreco(escreverPreco(item.price))}
            >
              {formatarPreco(item.price, 'pt')}
            </button>
          ) : (
            <form className={estilos.mudar} onSubmit={guardarPreco}>
              <input
                autoFocus
                inputMode="decimal"
                aria-label={`Novo preço de ${item.name_pt}`}
                aria-invalid={novoPreco === null}
                value={preco}
                onFocus={(evento) => evento.target.select()}
                onChange={(evento) => setPreco(evento.target.value)}
                onKeyDown={(evento) => {
                  if (evento.key === 'Escape') setPreco(null)
                }}
              />
              <button
                type="submit"
                aria-label="Guardar o preço"
                disabled={novoPreco === null || ocupado}
              >
                <Icone nome="certo" />
              </button>
              <button
                type="button"
                aria-label="Deixar o preço como estava"
                onClick={() => setPreco(null)}
              >
                <Icone nome="fechar" />
              </button>
            </form>
          )}
          <button
            type="button"
            role="switch"
            className={estilos.venda}
            aria-checked={item.available}
            aria-label={`${item.name_pt}: ${estado}`}
            data-escondido={estado === 'Escondido'}
            disabled={ocupado}
            onClick={aoMudarVenda}
          >
            {estado}
            <span className={estilos.interruptor} />
          </button>
          <a
            className={estilos.editar}
            href={`#/menu/${item.id}`}
            aria-label={`Editar ${item.name_pt}`}
          >
            Editar
          </a>
        </>
      )}
    </li>
  )
}

export default LinhaDoItem
