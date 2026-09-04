import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.jsx'
import CallLogs from './pages/calllogs/call.jsx'
import { BrowserRouter } from 'react-router-dom'
import AppRoutes from './Approutes.jsx'

createRoot(document.getElementById('root')).render(
  
  <BrowserRouter>
  <AppRoutes />
  </BrowserRouter>
)
