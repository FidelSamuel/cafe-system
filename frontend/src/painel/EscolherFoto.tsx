import { useRef } from 'react'
import Icone from '../balcao/Icone'
import type { useFoto } from './useFoto'
import estilos from './FormularioItem.module.css'

type Props = {
  foto: ReturnType<typeof useFoto>
  temFoto: boolean
  aoRemover: () => void
}

function EscolherFoto({ foto, temFoto, aoRemover }: Props) {
  const ficheiros = useRef<HTMLInputElement>(null)
  return (
    <>
      <input
        ref={ficheiros}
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
          onClick={() => ficheiros.current?.click()}
        >
          <Icone nome="foto" />
          {foto.aEnviar
            ? 'A enviar a foto…'
            : temFoto
              ? 'Mudar a foto'
              : 'Pôr uma foto'}
        </button>
        {temFoto && !foto.aEnviar && (
          <button type="button" onClick={aoRemover}>
            Remover a foto
          </button>
        )}
      </div>
      {foto.problema && (
        <p className={estilos.erro} role="alert">
          {foto.problema}
        </p>
      )}
    </>
  )
}

export default EscolherFoto
