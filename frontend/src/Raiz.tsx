import { lazy, Suspense } from 'react'
import App from './App'

// lazy: o tablet do cliente nunca descarrega o código do balcão.
const Balcao = lazy(() => import('./balcao/Balcao'))
const noBalcao = /^\/balcao\/?$/.test(window.location.pathname)

function Raiz() {
  if (!noBalcao) return <App />
  return (
    <Suspense>
      <Balcao />
    </Suspense>
  )
}

export default Raiz
