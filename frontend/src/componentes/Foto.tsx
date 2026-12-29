import { useState } from 'react'
import { enderecoDaFoto } from '../api'
import estilos from './Foto.module.css'

type Props = {
  endereco: string | null
  nome: string
}

function Foto({ endereco, nome }: Props) {
  const [falhou, setFalhou] = useState(false)

  if (endereco === null || falhou) {
    return (
      <span className={estilos.inicial} aria-hidden="true">
        {nome.charAt(0)}
      </span>
    )
  }
  return (
    <img
      className={estilos.foto}
      src={enderecoDaFoto(endereco)}
      alt=""
      onError={() => setFalhou(true)}
    />
  )
}

export default Foto
