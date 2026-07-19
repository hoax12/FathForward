import type { ActionStep } from '../../lib/types'

interface Props {
  steps: ActionStep[]
}

interface NumberedStep extends ActionStep {
  seqNum: number
}

function StepRow({ step }: { step: NumberedStep }) {
  return (
    <div className={`flex gap-4 items-start px-5 py-4 ${step.is_parallel ? 'bg-sky-50/60 pl-14' : 'bg-white'}`}>
      <div className={`mt-0.5 shrink-0 w-7 h-7 rounded-full flex items-center justify-center text-xs font-bold border-2 ${
        step.is_parallel
          ? 'border-sky-300 bg-sky-50 text-sky-600'
          : 'border-indigo-600 bg-indigo-600 text-white'
      }`}>
        {step.is_parallel ? '↳' : step.seqNum}
      </div>
      <div className="flex-1 min-w-0">
        {step.is_parallel && (
          <p className="text-xs font-semibold text-sky-600 uppercase tracking-wide mb-0.5">Do at the same time</p>
        )}
        <p className="text-sm text-gray-800 leading-relaxed">{step.description}</p>
        {step.deadline_note && (
          <p className="text-xs text-amber-700 font-semibold mt-1.5 flex items-center gap-1">
            <span>⏰</span> {step.deadline_note}
          </p>
        )}
      </div>
    </div>
  )
}

export default function ActionPlan({ steps }: Props) {
  const numbered: NumberedStep[] = steps.map((step, i) => ({
    ...step,
    seqNum: steps.slice(0, i + 1).filter(s => !s.is_parallel).length,
  }))

  return (
    <section className="rounded-xl overflow-hidden border border-indigo-100 shadow-sm">
      <div className="bg-gradient-to-r from-indigo-700 to-indigo-500 px-5 py-4 flex items-center gap-3">
        <span className="text-xl" aria-hidden>📋</span>
        <div>
          <h2 className="text-base font-semibold text-white">Your Action Plan</h2>
          <p className="text-indigo-200 text-xs mt-0.5">
            Step-by-step guidance based on your top matches
          </p>
        </div>
      </div>

      <div className="divide-y divide-gray-100">
        {numbered.map((step, i) => <StepRow key={i} step={step} />)}
      </div>

      <div className="bg-gray-50 border-t border-gray-100 px-5 py-3">
        <p className="text-xs text-gray-400">
          {numbered.filter(s => !s.is_parallel).length} required step{numbered.filter(s => !s.is_parallel).length !== 1 ? 's' : ''}
          {numbered.some(s => s.is_parallel) ? ` · ${numbered.filter(s => s.is_parallel).length} can run in parallel` : ''}
        </p>
      </div>
    </section>
  )
}
