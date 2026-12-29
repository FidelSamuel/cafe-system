import { lazy, Suspense } from 'react'
import App from './App'

// lazy: o tablet do cliente nunca descarrega o código do balcão nem do painel.
const Balcao = lazy(() => import('./balcao/Balcao'))
const Painel = lazy(() => import('./painel/Painel'))
const caminho = window.location.pathname.replace(/\/$/, '')

function Raiz() {
  if (caminho !== '/balcao' && caminho !== '/painel') return <App />
  return (
    <Suspense>{caminho === '/balcao' ? <Balcao /> : <Painel />}</Suspense>
  )
}

export default Raiz
