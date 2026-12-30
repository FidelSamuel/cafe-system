import { useCallback } from 'react'
import Icone from '../balcao/Icone'
import { useDadosComSessao } from '../painel/useDadosComSessao'
import { escreverDinheiro } from '../stock/medidas'
import { buscarMargens } from './apiFinancas'
import { separarMargens, type LucroDoItem } from './contas'
import estilos from './LucroPorItem.module.css'

type Props = {
  sessao: string
  versao: number
  aoPerderSessao: () => void
}

// Sem receita escreve-se a receita; com ela, faltam é os preços das compras.
function explicarFalta(item: LucroDoItem) {
  return item.missing_cost
    ? { texto: 'Falta o preço de um ingrediente', ligacao: '#/stock' }
    : {
        texto: 'Falta a receita',
        ligacao: item.missing_recipe
          ? `#/menu/${item.menu_item_id}/receita`
          : `#/menu/${item.menu_item_id}`,
      }
}

function LucroPorItem({ sessao, versao, aoPerderSessao }: Props) {
  const buscar = useCallback(() => buscarMargens(sessao), [sessao])
  const { dados } = useDadosComSessao(buscar, aoPerderSessao, versao)

  if (dados.fase !== 'pronto') {
    return (
      <p>
        {dados.fase === 'erro'
          ? 'Não foi possível mostrar os itens. Continuamos a tentar.'
          : 'A carregar os itens…'}
      </p>
    )
  }
  const { conhecidos, semCusto } = separarMargens(dados.valor)

  return (
    <div className={estilos.lucro}>
      <p className={estilos.nota}>
        De cada venda, quanto vai para os ingredientes e quanto fica. Ainda
        faltam o IVA, a luz, a renda e os ordenados.
      </p>
      {conhecidos.length > 0 && (
        <>
          <div className={estilos.legenda}>
            <span data-cor="custo">Ingredientes</span>
            <span data-cor="fica">Fica</span>
            <p>Os que deixam menos vêm primeiro</p>
          </div>
          <ul>
            {conhecidos.map((item) => (
              <li key={item.menu_item_id}>
                <a href={`#/menu/${item.menu_item_id}/receita`}>
                  <span className={estilos.nome}>
                    <strong>{item.name_pt}</strong>
                    <span>Vende-se a {escreverDinheiro(item.preco)}</span>
                  </span>
                  <span className={estilos.barra} aria-hidden="true">
                    <span
                      style={{
                        width: `${Math.min(100, (item.custo / (item.preco || 1)) * 100)}%`,
                      }}
                    />
                    {item.fica > 0 && <span />}
                  </span>
                  <span className={estilos.conta} data-perde={item.fica < 0}>
                    <strong>
                      {item.fica < 0 ? 'Perde ' : 'Fica '}
                      {escreverDinheiro(Math.abs(item.fica))}
                    </strong>
                    <span>custa {escreverDinheiro(item.custo)}</span>
                  </span>
                </a>
              </li>
            ))}
          </ul>
        </>
      )}
      {semCusto.length > 0 && (
        <section className={estilos.semCusto}>
          <h2>
            <Icone nome="alerta" tamanho={22} />
            Ainda não se sabe quanto custam
          </h2>
          <ul>
            {semCusto.map((item) => {
              const falta = explicarFalta(item)
              return (
                <li key={item.menu_item_id}>
                  <a href={falta.ligacao}>
                    <strong>{item.name_pt}</strong>
                    <span>{falta.texto}</span>
                    <Icone nome="abrir" tamanho={20} />
                  </a>
                </li>
              )
            })}
          </ul>
        </section>
      )}
    </div>
  )
}

export default LucroPorItem
