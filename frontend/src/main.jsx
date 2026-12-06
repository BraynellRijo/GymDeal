import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link, Navigate, Route, Routes } from 'react-router-dom'
import './style.css'

function Page({ title, children }) {
  return <main><header>GymDeal</header><h1>{title}</h1>{children}</main>
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/login" replace />} />
        <Route path="/login" element={<Page title="Iniciar sesión"><p>El acceso al gimnasio estará disponible próximamente.</p></Page>} />
        <Route path="/verificar-correo" element={<Page title="Verificar correo"><p>La verificación de cuenta estará disponible próximamente.</p><Link to="/login">Volver al inicio de sesión</Link></Page>} />
      </Routes>
    </BrowserRouter>
  )
}

createRoot(document.getElementById('root')).render(<App />)
