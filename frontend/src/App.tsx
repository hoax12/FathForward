import { Navigate, Route, Routes } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { capabilities } from './lib/conversation'
import ConversationPage from './pages/ConversationPage'
import IntakePage from './pages/IntakePage'
import ResultsPage from './pages/ResultsPage'

function Home() {
  const [features, setFeatures] = useState<{ conversation_enabled?: boolean; extraction_enabled?: boolean } | null>(null)
  useEffect(() => {
    let active = true
    capabilities().then(
      value => { if (active) setFeatures(value) },
      () => { if (active) setFeatures({}) },
    )
    return () => { active = false }
  }, [])
  if (features === null) return <p role="status" className="p-6">Loading PathForward…</p>
  return features.conversation_enabled ? <ConversationPage extractionEnabled={features.extraction_enabled === true} /> : <IntakePage />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/legacy" element={<IntakePage />} />
      <Route path="/results/:sessionId" element={<ResultsPage />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
