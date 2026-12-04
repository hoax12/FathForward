import { useEffect, useState, type FormEvent } from 'react'
import ExtractionExamples from './ExtractionExamples'
import * as api from '../lib/conversation'
import { display, fields, personas } from './conversationFields'

const primary = 'rounded-lg bg-indigo-700 px-4 py-2.5 font-semibold text-white hover:bg-indigo-800 disabled:opacity-50'
const secondary = 'rounded-lg border border-indigo-300 px-4 py-2.5 font-semibold text-indigo-800 hover:bg-indigo-50 disabled:opacity-50'
const labels = {
  true: 'Preliminary criteria met',
  false: 'Preliminary criteria not met',
  unknown: 'More information needed',
  referral: 'Contact the provider',
}

export default function ConversationPage({ extractionEnabled, publicDemo }: { extractionEnabled: boolean; publicDemo: boolean }) {
  const [owner, setOwner] = useState(api.remembered)
  const [state, setState] = useState<api.Snapshot | null>(null)
  const [question, setQuestion] = useState<api.Question | null>(null)
  const [results, setResults] = useState<api.Decision[] | null>(null)
  const [editing, setEditing] = useState<string | null>(null)
  const [selection, setSelection] = useState('')
  const [busy, setBusy] = useState(Boolean(owner))
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [fictionalText, setFictionalText] = useState('')
  const [proposals, setProposals] = useState<api.Facts>({})
  const [extractionMessage, setExtractionMessage] = useState('')

  function clear(expired = false) {
    api.forget()
    setOwner(null)
    setState(null)
    setQuestion(null)
    setResults(null)
    setEditing(null)
    setSelection('')
    setFictionalText('')
    setProposals({})
    setExtractionMessage('')
    setNotice(expired ? 'This session has expired or is unavailable. Start a new session to continue.' : '')
  }

  async function refresh(current: api.Owner) {
    const [snapshot, next] = await Promise.all([api.snapshot(current), api.nextQuestion(current)])
    setState(snapshot)
    setQuestion(next.question)
    setEditing(null)
    setSelection('')
  }

  function failed(reason: unknown) {
    if (reason instanceof api.ApiError && reason.status === 404) clear(true)
    else setError(reason instanceof Error ? reason.message : 'Something went wrong. Try again.')
  }

  useEffect(() => {
    if (!owner) return
    let active = true
    setBusy(true)
    Promise.all([api.snapshot(owner), api.nextQuestion(owner)]).then(
      ([snapshot, next]) => {
        if (active) { setState(snapshot); setQuestion(next.question); setBusy(false) }
      },
      reason => { if (active) { failed(reason); setBusy(false) } },
    )
    return () => { active = false }
  }, [owner])

  useEffect(() => {
    if (!owner || !state) return
    const timer = window.setTimeout(() => clear(true), Math.max(0, Date.parse(state.expires_at) - Date.now()))
    return () => window.clearTimeout(timer)
  }, [owner, state])

  async function act(work: () => Promise<void>) {
    setBusy(true)
    setError('')
    try { await work() }
    catch (reason) {
      failed(reason)
      if (owner && reason instanceof api.ApiError && reason.status === 409) {
        setResults(null)
        try { await refresh(owner) } catch (recovery) { failed(recovery) }
      }
    } finally { setBusy(false) }
  }

  const activeFact = editing ?? question?.fact
  const publicChoices: Record<string, [number, string][]> = {
    household_size: [1, 2, 3, 4].map(value => [value, String(value)]),
    annual_income: [25000, 32000, 48000, 70000].map(value => [value, `$${value.toLocaleString('en-US')}`]),
  }
  const fieldFor = (fact: string) => publicDemo && publicChoices[fact]
    ? { ...fields[fact], choices: publicChoices[fact] } : fields[fact]
  const field = activeFact ? fieldFor(activeFact) : undefined

  useEffect(() => {
    if (activeFact) document.getElementById('structured-answer')?.focus({ preventScroll: true })
  }, [activeFact, editing])

  useEffect(() => {
    if (results && !editing) document.getElementById('screening-results')?.focus()
  }, [results, editing])

  function answer(event: FormEvent) {
    event.preventDefault()
    if (!owner || !state || !activeFact || !field || !selection) return
    const value = field.choices ? field.choices[Number(selection)][0] : Number(selection)
    void act(async () => {
      await api.confirm(owner, state.revision, { [activeFact]: value }, activeFact)
      setResults(null)
      await refresh(owner)
    })
  }

  function edit(fact: string) {
    setEditing(fact)
    const value = state?.facts[fact]
    const choices = fieldFor(fact)?.choices
    const index = choices?.findIndex(([option]) => option === value) ?? -1
    setSelection(choices ? (index < 0 ? '' : String(index)) : String(value ?? ''))
  }

  function dismissProposal(fact: string) {
    setProposals(current => Object.fromEntries(Object.entries(current).filter(([name]) => name !== fact)))
  }

  return (
    <main className="min-h-screen bg-slate-50 px-4 py-8 text-slate-900 md:py-12">
      <div className="mx-auto max-w-4xl">
        <header className="mb-6">
          <h1 className="text-3xl font-bold tracking-tight">PathForward</h1>
          <p className="mt-2 max-w-2xl text-slate-700">Explore utility assistance with a fictional household. Real provider decisions require verification by the provider.</p>
        </header>
        {notice && <p role="status" className="mb-4 rounded-lg border border-amber-300 bg-amber-50 p-3">{notice}</p>}
        {error && <p role="alert" className="mb-4 rounded-lg border border-red-300 bg-red-50 p-3">{error}</p>}
        {busy && <p role="status" className="mb-3 text-sm text-slate-700">Working on your session…</p>}
        {!owner ? (
          <section className="rounded-xl border bg-white p-5">
            <h2 className="text-xl font-semibold">Choose a fictional household</h2>
            <div className="mt-4 grid gap-3 sm:grid-cols-3">
              {personas.map(persona => (
                <button key={persona.name} disabled={busy} className={secondary + ' text-left'} onClick={() => void act(async () => {
                  setOwner(await api.start(persona.id))
                  setNotice('')
                })}>
                  <span className="block">{persona.name}</span>
                  <span className="block text-sm font-normal">{persona.summary}</span>
                </button>
              ))}
            </div>
            {!publicDemo && <button disabled={busy} className={primary + ' mt-5'} onClick={() => void act(async () => {
              setOwner(await api.start())
              setNotice('')
            })}>Start blank session</button>}
          </section>
        ) : state && (
          <div className="grid items-start gap-5 md:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
            <section aria-label="Screening conversation" className="space-y-4">
              {extractionEnabled && !results && (
                <details className="rounded-xl border bg-white p-4">
                  <summary className="cursor-pointer font-semibold">Suggest answers from fictional text</summary>
                  <p className="my-2 text-sm text-slate-700">Submitting sends the text to the configured AI provider. Use fictional details only. Confirm each suggestion you want to use.</p>
                  <label htmlFor="fictional-text" className="block text-sm font-medium">Fictional household description</label>
                  <textarea id="fictional-text" className="my-2 w-full rounded-lg border border-slate-400 p-2"
                    value={fictionalText} maxLength={1000} onChange={event => setFictionalText(event.target.value)} />
                  <button type="button" className={secondary} disabled={busy || !fictionalText.trim()} onClick={() => {
                    const text = fictionalText
                    setFictionalText('')
                    setProposals({})
                    setExtractionMessage('')
                    void act(async () => {
                      const result = await api.extract(owner, state.revision, text)
                      setProposals(result.proposals)
                      setExtractionMessage(result.status === 'ready' && Object.keys(result.proposals).length
                        ? 'Review the suggested answers below.'
                        : 'No suggestions are available. Continue with the structured questions.')
                    })
                  }}>Request suggestions</button>
                  {extractionMessage && <p role="status" className="mt-2 text-sm">{extractionMessage}</p>}
                  {Object.entries(proposals).filter(([fact]) => fields[fact] && state.facts[fact] == null).map(([fact, value]) => (
                    <div key={fact} className="my-2 flex flex-wrap items-center gap-2 text-sm">
                      <span>{fields[fact].label}: {display(fact, value)}</span>
                      <button type="button" className={secondary} disabled={busy} onClick={() => void act(async () => {
                        await api.confirm(owner, state.revision, { [fact]: value }, fact)
                        dismissProposal(fact)
                        await refresh(owner)
                      })}>Confirm {fields[fact].label}</button>
                      <button type="button" className={secondary} disabled={busy} onClick={() => dismissProposal(fact)}>Dismiss</button>
                    </div>
                  ))}
                </details>
              )}
              {field && (!results || editing) ? (
                <form onSubmit={answer} className="rounded-xl border bg-white p-5" aria-busy={busy}>
                  <h2 className="text-lg font-semibold">{editing ? `Correct ${field.label.toLowerCase()}` : question?.prompt}</h2>
                  {!editing && <p className="mt-2 text-sm text-slate-700">{question?.why}</p>}
                  <label htmlFor="structured-answer" className="mt-4 block font-medium">{field.label}</label>
                  {field.choices ? (
                    <select id="structured-answer" required value={selection} onChange={e => setSelection(e.target.value)} className="mt-2 block w-full rounded-lg border border-slate-400 p-3">
                      <option value="">Choose an answer</option>
                      {field.choices.map(([, label], index) => <option key={label} value={String(index)}>{label}</option>)}
                    </select>
                  ) : (
                    <input id="structured-answer" required type="number" step={1} min={field.min} max={field.max} value={selection} onChange={e => setSelection(e.target.value)} className="mt-2 block w-full rounded-lg border border-slate-400 p-3" />
                  )}
                  <div className="mt-4 flex flex-wrap gap-2">
                    <button className={primary} disabled={busy || !selection}>Confirm answer</button>
                    {editing ? (
                      <button type="button" className={secondary} disabled={busy} onClick={() => { setEditing(null); setSelection('') }}>Cancel correction</button>
                    ) : (
                      <button type="button" className={secondary} disabled={busy} onClick={() => void act(async () => {
                        if (!activeFact) return
                        await api.questionEvent(owner, state.revision, activeFact, 'skipped')
                        await refresh(owner)
                      })}>Skip question</button>
                    )}
                  </div>
                </form>
              ) : !results && (
                <div className="rounded-xl border bg-white p-5">
                  <h2 className="text-lg font-semibold">Ready for preliminary screening</h2>
                  <p className="my-3 text-slate-700">Review your confirmed answers or use them to see the current outcomes.</p>
                  <button className={primary} disabled={busy} onClick={() => void act(async () => {
                    setResults((await api.screen(owner, state.revision)).decisions)
                  })}>See screening results</button>
                </div>
              )}
              {results && !editing && (
                <div className="space-y-3">
                  <h2 id="screening-results" tabIndex={-1} className="text-xl font-semibold">Preliminary screening results</h2>
                  {results.map(result => (
                    <article key={result.program} className="rounded-xl border bg-white p-4">
                      <h3 className="font-semibold">{result.title}</h3>
                      <p className="mt-1 font-medium text-indigo-800">{labels[result.disposition]}</p>
                      {result.data_kind === 'synthetic' && <p className="text-sm text-slate-700">Fictional example rules</p>}
                      <ul className="mt-2 list-disc space-y-1 pl-5 text-sm">
                        {result.explanations.map((reason, index) => <li key={index}>{reason}</li>)}
                      </ul>
                      <details className="mt-3 text-sm text-slate-700">
                        <summary className="cursor-pointer break-words font-medium text-indigo-800 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2">
                          Policy details for {result.title}
                        </summary>
                        <p className="mt-2 break-words">Policy version: {result.version}</p>
                      </details>
                      {result.sources.map((source, index) => <a key={source} href={source} className="mt-2 block break-all text-sm text-indigo-800 underline">Official source {index + 1} for {result.title}</a>)}
                    </article>
                  ))}
                </div>
              )}
            </section>
            <aside className="rounded-xl border bg-white p-4">
              <h2 className="font-semibold">Household answers</h2>
              <ul className="mt-3 divide-y">
                {[...new Set([...Object.keys(state.facts), ...state.skipped])].filter(fact => fields[fact]).map(fact => (
                  <li key={fact} className="flex items-center justify-between gap-2 py-2 text-sm">
                    <span>{fields[fact].label}<span className="block text-slate-700">{state.facts[fact] == null && state.skipped.includes(fact) ? 'Skipped' : display(fact, state.facts[fact])}</span></span>
                    <button disabled={busy} className="px-2 py-2 text-indigo-800 underline" onClick={() => edit(fact)} aria-label={`Edit ${fields[fact].label}`}>Edit</button>
                  </li>
                ))}
              </ul>
              <button className={secondary + ' mt-4 w-full'} disabled={busy} onClick={() => void act(async () => {
                await api.remove(owner)
                clear()
              })}>Delete this session</button>
            </aside>
          </div>
        )}
        {publicDemo && <ExtractionExamples />}
        {!publicDemo && <a href="/legacy" className="mt-6 inline-block text-sm text-indigo-800 underline">Legacy fixture wizard</a>}
      </div>
    </main>
  )
}
