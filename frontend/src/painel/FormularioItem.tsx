import { useState, type FormEvent } from 'react'
import type { Alergenio } from '../api'
import Icone from '../balcao/Icone'
import CartaoItem from '../componentes/CartaoItem'
import { IdiomaContext, type Idioma } from '../idioma'
import type {
  CategoriaDoPainel,
  DadosDoItem,
  ItemCompleto,
  ModoDeStock,
} from './apiPainel'
import CamposDeIdioma from './CamposDeIdioma'
import EscolherFoto from './EscolherFoto'
import { escreverPreco, lerPreco, TITULO_DA_PREVISAO } from './itens'
import { irPara } from './useCaminho'
import { explicarTraducao } from './traducao'
import { useFoto } from './useFoto'
import { useSegurarSaida } from './useSegurarSaida'
import estilos from './FormularioItem.module.css'

const MODOS: { modo: ModoDeStock; nome: string; ajuda: string }[] = [
  { modo: 'none', nome: 'Não contar', ajuda: 'Vende-se sempre' },
  {
    modo: 'on_demand',
    nome: 'Feito na hora',
    ajuda: 'Gasta os ingredientes ao vender',
  },
  {
    modo: 'batch',
    nome: 'Feito em fornadas',
    ajuda: 'Conta as unidades prontas',
  },
]

const VAZIO: DadosDoItem = {
  name_pt: '',
  name_en: null,
  name_es: null,
  description_pt: null,
  description_en: null,
  description_es: null,
  category_id: null,
  price: '',
  stock_mode: 'none',
  image_url: null,
  allergens: [],
  allergen_free: false,
}

type Props = {
  sessao: string
  item: ItemCompleto | null
  categorias: CategoriaDoPainel[]
  alergenios: Alergenio[]
  traduz: boolean
  aGuardar: boolean
  aoGuardar: (dados: DadosDoItem) => void
  aoRetirar: (item: ItemCompleto) => void
  aoPerderSessao: () => void
}

function copiar(item: ItemCompleto): DadosDoItem {
  return {
    name_pt: item.name_pt,
    name_en: item.name_en,
    name_es: item.name_es,
    description_pt: item.description_pt,
    description_en: item.description_en,
    description_es: item.description_es,
    category_id: item.category_id,
    price: escreverPreco(item.price),
    stock_mode: item.stock_mode,
    image_url: item.image_url,
    allergens: item.allergens,
    allergen_free: item.allergen_free,
  }
}

function FormularioItem({
  sessao,
  item,
  categorias,
  alergenios,
  traduz,
  aGuardar,
  aoGuardar,
  aoRetirar,
  aoPerderSessao,
}: Props) {
  const [inicio] = useState(() => (item === null ? VAZIO : copiar(item)))
  const [dados, setDados] = useState(inicio)
  // A pré-visualização mostra a língua em que se está a escrever.
  const [idioma, setIdioma] = useState<Idioma>('pt')
  const [aSair, setASair] = useState(false)

  const mudar = (parte: Partial<DadosDoItem>) =>
    setDados((antes) => ({ ...antes, ...parte }))
  const foto = useFoto(sessao, (image_url) => mudar({ image_url }), aoPerderSessao)

  const ler = (lingua: Idioma) => ({
    nome: dados[`name_${lingua}`] ?? '',
    descricao: dados[`description_${lingua}`] ?? '',
  })
  const preco = lerPreco(dados.price)
  const porGuardar = JSON.stringify(dados) !== JSON.stringify(inicio)
  const completo = dados.name_pt.trim() !== '' && preco !== null
  const contaStock = dados.stock_mode !== 'none'
  // Só depois de guardado é que o item aceita uma receita.
  const podeTerReceita = item !== null && item.stock_mode !== 'none'
  const semReceita = contaStock && (!podeTerReceita || item.missing_recipe)

  useSegurarSaida(porGuardar, () => setASair(true))

  function sair() {
    if (porGuardar) setASair(true)
    else irPara('')
  }

  function submeter(evento: FormEvent) {
    evento.preventDefault()
    if (completo) aoGuardar({ ...dados, price: preco })
  }

  function trocarAlergenio(codigo: string) {
    mudar({
      allergen_free: false,
      allergens: dados.allergens.includes(codigo)
        ? dados.allergens.filter((outro) => outro !== codigo)
        : [...dados.allergens, codigo],
    })
  }

  return (
    <form className={estilos.formulario} onSubmit={submeter}>
      <header className={estilos.topo}>
        <button
          type="button"
          className={estilos.voltar}
          aria-label="Voltar ao menu"
          onClick={sair}
        >
          <Icone nome="voltar" />
        </button>
        <h1>{dados.name_pt.trim() || 'Novo item'}</h1>
      </header>

      <div className={estilos.meio}>
        <div className={estilos.campos}>
          <CamposDeIdioma
            textos={{
              pt: ler('pt'),
              en: ler('en'),
              es: ler('es'),
            }}
            aoMudar={(lingua, campo, valor) =>
              mudar({
                [`${campo === 'nome' ? 'name' : 'description'}_${lingua}`]:
                  valor,
              })
            }
            aoEscolher={setIdioma}
            explicar={(lingua) =>
              explicarTraducao(
                lingua,
                ['name', 'description'],
                inicio,
                dados,
                item?.auto_translated ?? [],
                traduz,
              )
            }
            traduz={traduz}
          />

          <div className={estilos.lado}>
            <label className={estilos.preco}>
              Preço (€)
              <input
                inputMode="decimal"
                placeholder="1,60"
                required
                aria-invalid={dados.price !== '' && preco === null}
                value={dados.price}
                onChange={(evento) => mudar({ price: evento.target.value })}
              />
            </label>
            <label className={estilos.categoria}>
              Categoria
              <select
                value={dados.category_id ?? ''}
                onChange={(evento) =>
                  mudar({ category_id: Number(evento.target.value) || null })
                }
              >
                <option value="">Sem categoria</option>
                {categorias.map((categoria) => (
                  <option key={categoria.id} value={categoria.id}>
                    {categoria.name_pt}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {dados.price !== '' && preco === null && (
            <p className={estilos.erro}>Escreva o preço assim: 1,60</p>
          )}

          <section>
            <h2>Alergénios</h2>
            <div className={estilos.escolhas}>
              {alergenios.map((alergenio) => (
                <button
                  key={alergenio.code}
                  type="button"
                  aria-pressed={dados.allergens.includes(alergenio.code)}
                  onClick={() => trocarAlergenio(alergenio.code)}
                >
                  {alergenio.name_pt}
                </button>
              ))}
            </div>
            {dados.allergens.length === 0 && (
              <label className={estilos.confirmar}>
                <input
                  type="checkbox"
                  checked={dados.allergen_free}
                  onChange={(evento) =>
                    mudar({ allergen_free: evento.target.checked })
                  }
                />
                Confirmo que não leva nenhum destes 14
              </label>
            )}
            {dados.allergens.length === 0 && !dados.allergen_free && (
              <p className={estilos.receita}>
                <Icone nome="alerta" tamanho={20} />
                Por confirmar. Até lá, o tablet diz ao cliente que não há
                informação e que pergunte ao empregado.
              </p>
            )}
          </section>

          <section>
            <h2>Como se conta o stock</h2>
            <div className={estilos.modos}>
              {MODOS.map(({ modo, nome, ajuda }) => (
                <label key={modo}>
                  <input
                    type="radio"
                    name="stock"
                    checked={dados.stock_mode === modo}
                    onChange={() => mudar({ stock_mode: modo })}
                  />
                  <strong>{nome}</strong>
                  {ajuda}
                </label>
              ))}
            </div>
            {semReceita && (
              <p className={estilos.receita}>
                <Icone nome="alerta" tamanho={20} />
                {podeTerReceita
                  ? 'Falta a receita. Até lá, este item fica escondido dos clientes.'
                  : 'Ao guardar, passa logo à receita. Sem ela, o item fica escondido dos clientes.'}
              </p>
            )}
            {contaStock && podeTerReceita && (
              <a
                className={estilos.abrirReceita}
                href={`#/menu/${item.id}/receita`}
              >
                {item.missing_recipe ? 'Escrever a receita' : 'Ver a receita'}
              </a>
            )}
          </section>
        </div>

        <aside className={estilos.previsao}>
          <p>{TITULO_DA_PREVISAO[idioma]}</p>
          <IdiomaContext value={idioma}>
            {/* inert: é só para ver, os botões do cartão não funcionam aqui. */}
            <ul inert>
              <CartaoItem
                key={dados.image_url}
                item={{
                  ...dados,
                  id: 0,
                  name_pt: dados.name_pt.trim() || 'Nome do item',
                  price: preco ?? '0',
                  category: null,
                  allergens: alergenios.filter((alergenio) =>
                    dados.allergens.includes(alergenio.code),
                  ),
                }}
                aoAbrir={() => {}}
                aoAdicionar={() => {}}
              />
            </ul>
          </IdiomaContext>
          <EscolherFoto
            foto={foto}
            temFoto={dados.image_url !== null}
            aoRemover={() => mudar({ image_url: null })}
          />
        </aside>
      </div>

      {aSair ? (
        <footer className={estilos.fundo} role="alert">
          <p>Há mudanças por guardar.</p>
          <button type="button" onClick={() => setASair(false)}>
            Continuar a editar
          </button>
          <button
            type="button"
            className={estilos.perder}
            onClick={() => irPara('')}
          >
            Sair sem guardar
          </button>
        </footer>
      ) : (
        <footer className={estilos.fundo}>
          {item !== null && (
            <button
              type="button"
              className={estilos.retirar}
              disabled={aGuardar}
              onClick={() => aoRetirar(item)}
            >
              <Icone nome="arquivo" />
              Retirar do menu
            </button>
          )}
          <button
            type="button"
            className={estilos.cancelar}
            onClick={sair}
          >
            Cancelar
          </button>
          <button
            type="submit"
            className={estilos.guardar}
            disabled={!completo || aGuardar || foto.aEnviar}
          >
            <Icone nome="certo" />
            {aGuardar ? 'A guardar…' : 'Guardar'}
          </button>
        </footer>
      )}
    </form>
  )
}

export default FormularioItem
