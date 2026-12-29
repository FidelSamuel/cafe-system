import { useEffect, useRef, useState, type FormEvent } from 'react'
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
import { escreverPreco, faltaTraduzir, lerPreco } from './itens'
import { irPara } from './useCaminho'
import { useFoto } from './useFoto'
import estilos from './FormularioItem.module.css'

const IDIOMAS: { codigo: Idioma; nome: string; pedido: string }[] = [
  { codigo: 'pt', nome: 'Português', pedido: 'em português' },
  { codigo: 'en', nome: 'Inglês', pedido: 'em inglês' },
  { codigo: 'es', nome: 'Espanhol', pedido: 'em espanhol' },
]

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
  const escolherFicheiro = useRef<HTMLInputElement>(null)

  const mudar = (parte: Partial<DadosDoItem>) =>
    setDados((antes) => ({ ...antes, ...parte }))
  const foto = useFoto(sessao, (image_url) => mudar({ image_url }), aoPerderSessao)

  const preco = lerPreco(dados.price)
  const porGuardar = JSON.stringify(dados) !== JSON.stringify(inicio)
  const completo = dados.name_pt.trim() !== '' && preco !== null
  const semReceita =
    dados.stock_mode !== 'none' &&
    (item === null || item.stock_mode === 'none' || item.missing_recipe)

  useEffect(() => {
    if (!porGuardar) return
    const avisar = (evento: BeforeUnloadEvent) => evento.preventDefault()
    // As ligações do menu mudavam de tela e perdia-se tudo sem aviso.
    const segurar = (evento: MouseEvent) => {
      const alvo = evento.target instanceof Element ? evento.target : null
      if (!alvo?.closest('a[href^="#"]')) return
      evento.preventDefault()
      setASair(true)
    }
    window.addEventListener('beforeunload', avisar)
    document.addEventListener('click', segurar, true)
    return () => {
      window.removeEventListener('beforeunload', avisar)
      document.removeEventListener('click', segurar, true)
    }
  }, [porGuardar])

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
          <div className={estilos.idiomas}>
            {IDIOMAS.map(({ codigo, nome, pedido }) => {
              const falta =
                codigo === 'pt'
                  ? dados.name_pt.trim() === ''
                  : faltaTraduzir(dados, codigo)
              return (
                <fieldset
                  key={codigo}
                  data-falta={falta}
                  onFocus={() => setIdioma(codigo)}
                >
                  <legend>
                    {nome}
                    <Icone nome={falta ? 'alerta' : 'certo'} tamanho={18} />
                  </legend>
                  <input
                    aria-label={`Nome ${pedido}`}
                    placeholder={`Nome ${pedido}`}
                    maxLength={120}
                    required={codigo === 'pt'}
                    value={dados[`name_${codigo}`] ?? ''}
                    onChange={(evento) =>
                      mudar({ [`name_${codigo}`]: evento.target.value })
                    }
                  />
                  <textarea
                    aria-label={`Descrição ${pedido}`}
                    placeholder={`Descrição ${pedido}`}
                    maxLength={1000}
                    rows={4}
                    value={dados[`description_${codigo}`] ?? ''}
                    onChange={(evento) =>
                      mudar({ [`description_${codigo}`]: evento.target.value })
                    }
                  />
                </fieldset>
              )
            })}
          </div>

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
                Sem receita, este item fica escondido dos clientes. Enquanto não
                a tiver, escolha “Não contar”.
              </p>
            )}
          </section>
        </div>

        <aside className={estilos.previsao}>
          <p>É assim que o cliente vê</p>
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
          <input
            ref={escolherFicheiro}
            type="file"
            hidden
            accept="image/jpeg,image/png,image/webp"
            onChange={(evento) => {
              const ficheiro = evento.target.files?.[0]
              // Limpa a escolha, para se poder escolher o mesmo ficheiro outra vez.
              evento.target.value = ''
              if (ficheiro) foto.enviar(ficheiro)
            }}
          />
          <div className={estilos.botoesDaFoto}>
            <button
              type="button"
              disabled={foto.aEnviar}
              onClick={() => escolherFicheiro.current?.click()}
            >
              <Icone nome="foto" />
              {foto.aEnviar
                ? 'A enviar a foto…'
                : dados.image_url === null
                  ? 'Pôr uma foto'
                  : 'Mudar a foto'}
            </button>
            {dados.image_url !== null && !foto.aEnviar && (
              <button type="button" onClick={() => mudar({ image_url: null })}>
                Remover a foto
              </button>
            )}
          </div>
          {foto.problema && (
            <p className={estilos.erro} role="alert">
              {foto.problema}
            </p>
          )}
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
