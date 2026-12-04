import { useEffect, useState } from 'react'
import { capabilities } from './lib/conversation'
import ConversationPage from './pages/ConversationPage'
import IntakePage from './pages/IntakePage'
import ResultsPage from './pages/ResultsPage'

type Features = Awaited<ReturnType<typeof capabilities>>

export default function App() {
  const [features, setFeatures] = useState<Features | null>(null)
  const [error, setError] = useState(false)
  useEffect(() => {
    let active = true
    capabilities().then(
      value => { if (active) setFeatures(value) },
      () => { if (active) setError(true) },
    )
    return () => { active = false }
  }, [])
  if (error) return <main className="p-6"><p role="alert">PathForward is temporarily unavailable.</p>
    <button className="mt-3 underline" onClick={() => window.location.reload()}>Try again</button></main>
  if (features === null) return <p role="status" className="p-6">Loading PathForward…</p>
  if (!features.public_demo) {
    const result = /^\/results\/([0-9a-f-]{36})\/?$/.exec(window.location.pathname)
    if (result) return <ResultsPage sessionId={result[1]} />
    if (window.location.pathname === '/legacy' || !features.conversation_enabled) return <IntakePage />
  }
  if (!features.conversation_enabled) return <main className="p-6" role="alert">The fictional demo is temporarily unavailable.</main>
  return <ConversationPage extractionEnabled={features.extraction_enabled === true}
    publicDemo={features.public_demo === true} />
}
