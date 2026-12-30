const DESENHOS = {
  menu: 'M4 7h16M4 12h16M4 17h16',
  pedido: 'M6 3h12v18l-3-2-3 2-3-2-3 2zM9 8h6M9 12h6',
  panela:
    'M5 10h14v6a4 4 0 0 1-4 4H9a4 4 0 0 1-4-4zM3 10h18M9 6V4M12 6V3M15 6V4',
  certo: 'M5 12.5l4.5 4.5L19 7.5',
  levar: 'M4 17h16M6 17a6 6 0 0 1 12 0M12 11V9M3 20h18',
  relogio: 'M12 21a9 9 0 1 0 0-18 9 9 0 0 0 0 18zM12 7v5l3 2',
  nota: 'M4 5h16v11H10l-5 4v-4H4z',
  dinheiro:
    'M3 7h18v10H3zM12 14.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5M6 10v4M18 10v4',
  mao: 'M7 11V6a1.5 1.5 0 0 1 3 0v4V4.5a1.5 1.5 0 0 1 3 0V10V6a1.5 1.5 0 0 1 3 0v7c0 5-2 8-6 8-3 0-4-2-6-6-.8-1.8 1.5-2.8 3-1z',
  mesa: 'M3 9h18M5 9l1-3h12l1 3M7 9v11M17 9v11',
  esgotado: 'M5 7h14l-1 13H6zM9 7a3 3 0 0 1 6 0M10 12l4 4M14 12l-4 4',
  cartao: 'M3 6h18v12H3zM3 10h18M7 15h4',
  telemovel: 'M8 3h8v18H8zM11 18h2',
  fechar: 'M6 6l12 12M18 6L6 18',
  garfo:
    'M7 3v8M4.5 3v5a2.5 2.5 0 0 0 5 0V3M7 11v10M17 21v-7M17 14c-2 0-3-2-3-5.5S15.5 3 17 3z',
  mais: 'M12 5v14M5 12h14',
  foto: 'M4 7h4l2-3h4l2 3h4v12H4zM12 16.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7',
  alerta: 'M12 4l9 16H3zM12 10v4M12 17v.3',
  subir: 'M12 19V6M6 11l6-6 6 6',
  descer: 'M12 5v13M6 13l6 6 6-6',
  caixa: 'M12 3l8 4.500v9L12 21l-8-4.500v-9zM4 7.500l8 4.500 8-4.500M12 12v9',
  forno: 'M4 4h16v16H4zM4 9h16M8 6.500v.1M12 6.500v.1M7 12h10v5H7z',
  lixo: 'M5 7h14M9 7V4h6v3M7 7l1 13h8l1-13',
  calendario: 'M4 6h16v14H4zM4 10h16M8 3v4M16 3v4',
  tablet: 'M5 3h14v18H5zM10.5 18h3',
  copiar: 'M8 8h12v12H8zM16 8V4H4v12h4',
  euro: 'M17 6.5A7 7 0 1 0 17 17.5M4 10.5h9M4 13.5h8',
  descarregar: 'M12 4v11M7 11l5 5 5-5M5 20h14',
  abrir: 'M9 6l6 6-6 6',
  definicoes:
    'M4 7h9M17 7h3M4 17h3M11 17h9M15 9.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5M9 19.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5',
  voltar: 'M15 6l-6 6 6 6',
  arquivo: 'M4 5h16v4H4zM6 9v11h12V9M10 13h4',
  painel: 'M4 4h7v7H4zM13 4h7v4h-7zM13 11h7v9h-7zM4 14h7v6H4z',
  som: 'M4 10v4h3l5 4V6L7 10zM16 9a4 4 0 0 1 0 6M18.5 6.5a8 8 0 0 1 0 11',
  semSom: 'M4 10v4h3l5 4V6L7 10zM16 9.5l5 5M21 9.5l-5 5',
  sair: 'M14 4H6v16h8M10 12h10M17 9l3 3-3 3',
}

export type NomeDoIcone = keyof typeof DESENHOS

type Props = { nome: NomeDoIcone; tamanho?: number }

// Usa a cor do texto à volta (currentColor), por isso serve em qualquer fundo.
function Icone({ nome, tamanho = 24 }: Props) {
  return (
    <svg
      width={tamanho}
      height={tamanho}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      style={{ flex: 'none' }}
      aria-hidden="true"
    >
      <path d={DESENHOS[nome]} />
    </svg>
  )
}

export default Icone
