import { useState } from 'react'
import { extractionExamples, type ExtractionExample } from '../lib/conversation'
import { display, fields } from './conversationFields'

export default function ExtractionExamples() {
  const [examples, setExamples] = useState<ExtractionExample[]>([])
  const [selected, setSelected] = useState('')
  const [state, setState] = useState<'idle' | 'loading' | 'ready' | 'error'>('idle')
  const example = examples.find(item => item.id === selected)

  async function load() {
    setState('loading')
    try {
      const data = await extractionExamples()
      setExamples(data.examples)
      setSelected(data.examples[0]?.id ?? '')
      setState('ready')
    } catch {
      setState('error')
    }
  }

  return (
    <details className="mt-6 rounded-xl border bg-white p-4" onToggle={event => {
      if (event.currentTarget.open && state === 'idle') void load()
    }}>
      <summary className="cursor-pointer font-semibold">Mocked AI extraction examples</summary>
      <p className="my-3 text-sm text-slate-700">These server-provided fictional messages show how suggested facts would look. Outputs are mocked and separate from your keyless screening session.</p>
      {state === 'loading' && <p role="status">Loading fictional examples…</p>}
      {state === 'error' && <div><p role="alert">The examples could not be loaded.</p>
        <button className="py-2 text-indigo-800 underline" type="button" onClick={() => void load()}>Try examples again</button></div>}
      {examples.length > 0 && (
        <>
          <label htmlFor="mock-extraction-example" className="block font-medium">Fictional example</label>
          <select id="mock-extraction-example" value={selected} onChange={event => setSelected(event.target.value)}
            className="my-2 block w-full rounded-lg border border-slate-400 p-3">
            {examples.map(item => <option key={item.id} value={item.id}>{item.title}</option>)}
          </select>
          {example && <div aria-live="polite" className="space-y-2">
            <p>{example.message}</p>
            <p className="font-semibold">Mocked proposals</p>
            {Object.keys(example.proposals).length === 0
              ? <p>Unknown. The fictional facts conflict.</p>
              : <dl>{Object.entries(example.proposals).map(([name, value]) => (
                <div key={name} className="flex flex-wrap justify-between gap-2 py-1">
                  <dt>{fields[name]?.label ?? name}</dt><dd>{display(name, value)}</dd>
                </div>
              ))}</dl>}
          </div>}
        </>
      )}
    </details>
  )
}
