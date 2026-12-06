import React, { useEffect, useState } from 'react'
import { DashboardLayout, type NavTab } from './layouts/DashboardLayout'
import { AuditLedgerPage } from './pages/AuditLedgerPage'
import { BenchmarkPage } from './pages/BenchmarkPage'
import { CallExplorerPage } from './pages/CallExplorerPage'
import { DashboardPage } from './pages/DashboardPage'
import { RulesPage } from './pages/RulesPage'
import { SettingsPage } from './pages/SettingsPage'
import { api } from './services/api'

export function App() {
  const [tab, setTab] = useState<NavTab>('dashboard')
  const [ledgerVerified, setLedgerVerified] = useState<boolean | null>(null)
  const [violatingCount, setViolatingCount] = useState<number>(0)
  const [lastUpdated, setLastUpdated] = useState<string>(new Date().toLocaleString())

  useEffect(() => {
    void api
      .getAnalyticsSummary()
      .then((res) => {
        setLedgerVerified(res.ledger_verified)
        setViolatingCount(res.violating_calls)
        setLastUpdated(new Date().toLocaleString())
      })
      .catch(() => setLedgerVerified(null))
  }, [tab])

  return (
    <DashboardLayout
      activeTab={tab}
      onTabChange={setTab}
      ledgerVerified={ledgerVerified}
      violatingCount={violatingCount}
      lastUpdated={lastUpdated}
    >
      {tab === 'dashboard' && <DashboardPage onNavigate={setTab} />}
      {tab === 'calls' && <CallExplorerPage />}
      {tab === 'audit' && <AuditLedgerPage />}
      {tab === 'rules' && <RulesPage />}
      {tab === 'benchmark' && <BenchmarkPage />}
      {tab === 'settings' && <SettingsPage />}
    </DashboardLayout>
  )
}

export default App
