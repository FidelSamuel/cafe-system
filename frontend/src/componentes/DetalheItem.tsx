import { useState } from 'react'
import type { ItemCardapio } from '../api'
import { formatarPreco } from '../formatar'
import { nomeNoIdioma, useIdioma } from '../idioma'
import { MAXIMO_NOTA, somarPrecos, type Linha } from '../pedido'
import estilos from './DetalheItem.module.css'
import Foto from './Foto'
import Janela from './Janela'
import Quantidade from './Quantidade'

type Props = {
  item: ItemCardapio
  linha: Linha | undefined
  aoFechar: () => void
  aoGuardar: (linha: Linha) => void
}

function DetalheItem({ item, linha, aoFechar, aoGuardar }: Props) {
  const { idioma, textos } = useIdioma()
  const [quantidade, setQuantidade] = useState(linha?.quantidade ?? 1)
  const [nota, setNota] = useState(linha?.nota ?? '')

  const nome = nomeNoIdioma(item, idioma)
  const descricao = item[`description_${idioma}`] || item.description_pt
  const nova = { item, quantidade, nota: nota.trim() }

  return (
    <Janela idDoTitulo="nome-do-item" aoFechar={aoFechar}>
      <div className={estilos.corpo}>
        <div className={estilos.moldura}>
          <Foto endereco={item.image_url} nome={nome} />
        </div>

        <div className={estilos.texto}>
          <h2 id="nome-do-item" className={estilos.nome}>
            {nome}
          </h2>
          <p className={estilos.preco}>{formatarPreco(item.price, idioma)}</p>
          {descricao && <p className={estilos.descricao}>{descricao}</p>}

          <h3 className={estilos.rotulo}>{textos.alergenios}</h3>
          {item.allergens.length > 0 ? (
            <ul className={estilos.alergenios}>
              {item.allergens.map((alergenio) => (
                <li key={alergenio.code}>{nomeNoIdioma(alergenio, idioma)}</li>
              ))}
            </ul>
          ) : (
            <p>
              {item.allergen_free
                ? textos.livreDeAlergenios
                : textos.semAlergenios}
            </p>
          )}

          <label className={estilos.rotulo} htmlFor="nota-do-item">
            {textos.algumaNota}
          </label>
          <textarea
            id="nota-do-item"
            className={estilos.nota}
            placeholder={textos.exemploNota}
            maxLength={MAXIMO_NOTA}
            value={nota}
            onChange={(evento) => setNota(evento.target.value)}
          />

          <div className={estilos.acoes}>
            <Quantidade
              nome={nome}
              valor={quantidade}
              minimo={1}
              aoMudar={setQuantidade}
            />
            <button
              type="button"
              className={estilos.guardar}
              onClick={() => aoGuardar(nova)}
            >
              <span>{linha ? textos.atualizar : textos.adicionar}</span>
              <span>{formatarPreco(somarPrecos([nova]), idioma)}</span>
            </button>
          </div>
        </div>
      </div>
    </Janela>
  )
}

export default DetalheItem
