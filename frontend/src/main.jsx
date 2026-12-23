import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.jsx'
import './index.css'
import { getFirebaseStatus } from './firebase'

if (import.meta.env.DEV) {
  const fbStatus = getFirebaseStatus()
  if (fbStatus.initialized) {
    console.info(`[Firebase] Initialized for project "${fbStatus.projectId}"`)
  } else {
    console.info('[Firebase] Awaiting Web App keys in frontend/.env')
  }
}

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
