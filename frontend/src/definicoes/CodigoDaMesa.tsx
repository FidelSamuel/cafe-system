import qrcode from 'qrcode-generator'
import { ligacaoDaMesa } from '../codigoDaMesa'
import Gaveta from '../stock/Gaveta'
import BotaoCopiar from './BotaoCopiar'
import campos from '../stock/Campos.module.css'
import estilos from './Definicoes.module.css'

type Props = { numero: number; codigo: string; aoFechar: () => void }

// Desenha os quadrados pretos de um código QR num só traço de SVG.
function desenhar(texto: string) {
  const qr = qrcode(0, 'M')
  qr.addData(texto)
  qr.make()
  const lado = qr.getModuleCount()
  const posicoes = Array.from({ length: lado }, (_, i) => i)
  const traco = posicoes
    .flatMap((y) =>
      posicoes.map((x) => (qr.isDark(y, x) ? `M${x} ${y}h1v1h-1z` : '')),
    )
    .join('')
  return { lado, traco }
}

// A margem branca faz parte do código: sem ela, muitas câmaras não o leem.
const MARGEM = 4

function CodigoDaMesa({ numero, codigo, aoFechar }: Props) {
  const { lado, traco } = desenhar(ligacaoDaMesa(codigo))
  const total = lado + MARGEM * 2
  const soNesteComputador = ['localhost', '127.0.0.1'].includes(
    window.location.hostname,
  )

  return (
    <Gaveta
      titulo={`Ligar a mesa ${numero}`}
      botao="Já está ligado"
      pronto
      ocupado={false}
      problema={null}
      aoConfirmar={aoFechar}
      aoFechar={aoFechar}
    >
      <ol className={estilos.passos}>
        <li>Abra a câmara do tablet da mesa {numero}.</li>
        <li>Aponte para este código e toque na ligação.</li>
      </ol>
      <svg
        className={estilos.qr}
        viewBox={`${-MARGEM} ${-MARGEM} ${total} ${total}`}
        role="img"
        aria-label={`Código QR da mesa ${numero}`}
        shapeRendering="crispEdges"
      >
        <path d={traco} />
      </svg>
      <BotaoCopiar texto={codigo} nome="Sem câmara? Copiar o código" />
      <p className={campos.atencao}>
        Só aparece uma vez, e só serve para a mesa {numero}. Não o fotografe nem
        o envie: quem o tiver faz pedidos por esta mesa.
      </p>
      {soNesteComputador && (
        <p className={campos.ajuda}>
          O sistema ainda só existe neste computador, por isso a câmara do
          tablet não o consegue abrir. Para já, copie o código.
        </p>
      )}
    </Gaveta>
  )
}

export default CodigoDaMesa
