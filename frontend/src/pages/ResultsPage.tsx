import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import type { RoutingResult } from '../lib/types'
import { fetchResults } from '../lib/api'
import ProgramCard from '../components/Results/ProgramCard'
import ActionPlan from '../components/Results/ActionPlan'
import IntentBadge from '../components/Results/IntentBadge'

function LoadingScreen() {
  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="text-center">
        <div className="w-14 h-14 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin mx-auto mb-5" />
        <p className="text-gray-800 font-semibold text-lg">Matching your profile…</p>
        <p className="text-gray-400 text-sm mt-2">Checking eligibility across LA County programs</p>
        <div className="mt-5 flex justify-center gap-1.5">
          {['Evaluating needs', 'Scoring programs', 'Building plan'].map((label, i) => (
            <span
              key={label}
              className="text-xs px-2.5 py-1 rounded-full bg-indigo-100 text-indigo-600 font-medium"
              style={{ animationDelay: `${i * 0.3}s` }}
            >
              {label}
            </span>
          ))}
        </div>
      </div>
    </div>
  )
}

function ErrorScreen({ message }: { message: string }) {
  return (
    <div className="min-h-screen bg-gray-50 flex items-center justify-center p-4">
      <div className="text-center max-w-sm">
        <div className="w-12 h-12 rounded-full bg-red-100 flex items-center justify-center mx-auto mb-4 text-xl font-bold text-red-500">
          !
        </div>
        <p className="text-gray-800 font-semibold mb-1">Something went wrong</p>
        <p className="text-sm text-red-600 mb-6">{message}</p>
        <Link to="/" className="text-indigo-600 hover:underline text-sm font-medium">
          ← Start a new search
        </Link>
      </div>
    </div>
  )
}

const CARDS_DEFAULT = 5

export default function ResultsPage() {
  const { sessionId } = useParams<{ sessionId: string }>()
  const [result, setResult] = useState<RoutingResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [showAll, setShowAll] = useState(false)

  useEffect(() => {
    if (!sessionId) return
    let active = true

    const poll = async () => {
      try {
        const data = await fetchResults(sessionId)
        if (!active) return
        if (data !== null) {
          setResult(data)
        } else {
          setTimeout(poll, 1500)
        }
      } catch (err) {
        if (!active) return
        setError(err instanceof Error ? err.message : 'Failed to load results')
      }
    }

    void poll()
    return () => {
      active = false
    }
  }, [sessionId])

  if (error) return <ErrorScreen message={error} />
  if (!result) return <LoadingScreen />

  const { classified_intent, ranked_matches, action_plan, fairness_flags, generated_at } = result
  const topAmount = ranked_matches.find(m => m.max_amount != null)?.max_amount

  return (
    <div className="min-h-screen bg-gray-50">
      <div className="max-w-3xl mx-auto px-4 py-8">

        {/* Header */}
        <div className="flex items-start justify-between mb-5">
          <div>
            <Link to="/" className="text-sm text-indigo-600 hover:underline block mb-2 font-medium">
              ← New search
            </Link>
            <h1 className="text-2xl font-bold text-gray-900">Your Matches</h1>
          </div>
          <IntentBadge intent={classified_intent} />
        </div>

        {/* Stats bar */}
        <div className="flex gap-3 mb-6 flex-wrap">
          <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm shadow-sm">
            <span className="text-indigo-500 font-bold">{ranked_matches.length}</span>
            <span className="text-gray-500">programs matched</span>
          </div>
          {topAmount != null && (
            <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm shadow-sm">
              <span className="text-green-600 font-bold">Up to ${topAmount.toLocaleString()}</span>
              <span className="text-gray-500">available</span>
            </div>
          )}
          {action_plan.length > 0 && (
            <div className="flex items-center gap-2 bg-white border border-gray-200 rounded-lg px-3 py-2 text-sm shadow-sm">
              <span className="text-purple-500 font-bold">{action_plan.length}</span>
              <span className="text-gray-500">action steps</span>
            </div>
          )}
        </div>

        {/* Fairness flags */}
        {fairness_flags.length > 0 && (
          <div className="mb-5 p-3 bg-amber-50 border border-amber-200 rounded-lg text-sm text-amber-800">
            ⚠️ {fairness_flags.join(' · ')}
          </div>
        )}

        {/* Program cards */}
        <div className="space-y-4 mb-8">
          {ranked_matches.length === 0 ? (
            <div className="text-center py-16 text-gray-400">
              <p className="text-lg mb-1">No programs matched</p>
              <p className="text-sm">Try adjusting your profile details.</p>
            </div>
          ) : (
            <>
              {(showAll ? ranked_matches : ranked_matches.slice(0, CARDS_DEFAULT)).map((match, i) => (
                <ProgramCard key={match.program_id} match={match} rank={i + 1} />
              ))}
              {ranked_matches.length > CARDS_DEFAULT && (
                <button
                  onClick={() => setShowAll(s => !s)}
                  className="w-full py-2.5 text-sm font-medium text-indigo-600 border border-indigo-200 rounded-xl bg-white hover:bg-indigo-50 transition-colors"
                >
                  {showAll
                    ? 'Show fewer programs ↑'
                    : `Show ${ranked_matches.length - CARDS_DEFAULT} more programs ↓`}
                </button>
              )}
            </>
          )}
        </div>

        {/* Action Plan */}
        {action_plan.length > 0 && <ActionPlan steps={action_plan} />}

        {/* Footer */}
        <p className="text-xs text-gray-400 text-center mt-8">
          Generated {new Date(generated_at).toLocaleString()} · LA County demo scope only
        </p>
      </div>
    </div>
  )
}
