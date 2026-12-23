// SPDX-License-Identifier: MIT
// Copyright (C) 2026 POULIDOR Audit & Développement (Valérian Poulidor)

import { useState, useEffect } from 'react'
import { Outlet } from '@tanstack/react-router'
import { useConfig } from '@poulidor/hub-socle/context/ConfigContext.jsx'
import { useAuth } from '@poulidor/hub-socle/context/AuthContext.jsx'
import Header from '@poulidor/hub-socle/components/Header.jsx'
import MessageBanner from '@poulidor/hub-socle/components/MessageBanner.jsx'
import MessageArchive from '@poulidor/hub-socle/components/MessageArchive.jsx'

export function RootLayout() {
  const [theme, setTheme] = useState(() =>
    localStorage.getItem('theme') || 'light'
  )
  const config = useConfig()
  // `reconnecting` : état « reconnexion » exposé par le socle 2.52.0
  // (contrat « session résiliente » — true pendant le backoff du refresh quand
  // le Hub est injoignable ; JAMAIS levé sur un 401/403, qui déconnecte).
  const { isAuthenticated, restoring, ssoChecking, reconnecting } = useAuth()

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('theme', theme)
  }, [theme])

  const toggleTheme = () => {
    setTheme(prev => prev === 'dark' ? 'light' : 'dark')
  }

  if (!config.loaded) {
    return (
      <div className="loading">
        <p>Chargement de la configuration...</p>
      </div>
    )
  }

  // Boot d'authentification en cours (restauration silencieuse du refresh
  // token, ou vérification SSO auprès du Hub) : on ne montre ni l'écran
  // « Se connecter » ni une page vide — un simple état de connexion.
  const authBootstrapping = !isAuthenticated && (restoring || ssoChecking)

  return (
    <div className="app">
      <Header theme={theme} toggleTheme={toggleTheme} />
      {/* Bandeau « reconnexion » (OPTIONNEL — l'app peut le retirer ; il
          démontre le contrat « session résiliente » du socle 2.52.0) :
          indisponible Hub = retry avec backoff, la session n'est PAS perdue,
          aucune déconnexion à gérer ici — le socle s'en charge. */}
      {isAuthenticated && reconnecting && (
        <div className="reconnect-banner" role="status">
          Reconnexion en cours…
        </div>
      )}
      <div className="container">
        {authBootstrapping ? (
          <div className="loading">
            <p>Connexion au Hub...</p>
          </div>
        ) : (
          <Outlet />
        )}
      </div>
      {/* Messagerie Hub (SSE) — flottants, null si non authentifié */}
      <MessageBanner />
      <MessageArchive />
    </div>
  )
}
