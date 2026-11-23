'use client'

import { useState } from 'react'
import { Database, Download, FlaskConical, RefreshCw } from 'lucide-react'

type Job = { status: string; mode: string; counts?: Record<string, number>; manifest?: string; error?: string }

export function DataLabPanel() {
  const [mode, setMode] = useState<'starter' | 'full'>('starter')
  const [seed, setSeed] = useState('20261022')
  const [job, setJob] = useState<Job | null>(null)
  const [busy, setBusy] = useState(false)

  async function refreshJob() { const response = await fetch(`/api/data-lab/generate?mode=${mode}`); setJob(response.ok ? await response.json() : null) }

  async function runGeneration() {
    setBusy(true)
    setJob({ status: 'queued', mode })
    try {
      const response = await fetch('/api/data-lab/generate', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ mode, seed: Number(seed) }) })
      const next = await response.json()
      setJob(next)
    } catch (error) {
      setJob({ status: 'failed', mode, error: error instanceof Error ? error.message : 'Generation request failed.' })
    } finally { setBusy(false) }
  }

  return <div className="grid gap-4 lg:grid-cols-[1.2fr_1fr]"><div className="rounded-xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><div><h3 className="text-sm font-semibold">Generation configuration</h3><p className="mt-1 text-xs text-slate-400">Seeded exports with manifests, checksums and validation.</p></div><FlaskConical className="text-indigo-500" size={18} /></div><div className="mt-5 grid gap-3 sm:grid-cols-2"><label className="text-xs font-medium text-slate-600">Dataset mode<select value={mode} onChange={event => setMode(event.target.value as 'starter' | 'full')} className="mt-2 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-xs"><option value="starter">Starter dataset</option><option value="full">Full dataset</option></select></label><label className="text-xs font-medium text-slate-600">Seed input<input value={seed} onChange={event => setSeed(event.target.value.replace(/\D/g, '').slice(0, 12))} className="mt-2 w-full rounded-lg border border-slate-200 px-3 py-2 text-xs" inputMode="numeric" /></label></div><button onClick={runGeneration} disabled={busy || seed.length === 0} className="mt-5 flex items-center gap-2 rounded-lg bg-[#18243a] px-3 py-2 text-xs font-semibold text-white disabled:cursor-not-allowed disabled:bg-slate-200 disabled:text-slate-500"><Database size={14} /> {busy ? 'Running generation…' : 'Generate dataset'}</button></div><div className="rounded-xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><div><h3 className="text-sm font-semibold">Latest job</h3><p className="mt-1 text-xs text-slate-400">Actual worker status, not a simulated completion.</p></div><button onClick={refreshJob} className="rounded-lg p-2 text-slate-400 hover:bg-slate-50" aria-label="Refresh job"><RefreshCw size={15} /></button></div>{job ? <div className="mt-5 rounded-xl bg-slate-50 p-4"><div className="flex items-center justify-between"><span className="text-xs font-semibold capitalize text-slate-700">{job.status}</span><span className="text-[10px] text-slate-400">{job.mode}</span></div>{job.counts && <div className="mt-4 grid grid-cols-2 gap-2">{Object.entries(job.counts).slice(0, 6).map(([key, value]) => <div key={key}><p className="text-[10px] text-slate-400">{key.replaceAll('_', ' ')}</p><p className="text-sm font-semibold text-slate-700">{value.toLocaleString()}</p></div>)}</div>}{job.manifest && <a href={job.manifest} download className="mt-4 inline-flex items-center gap-2 text-xs font-semibold text-indigo-600"><Download size={13} /> Download manifest</a>}{job.error && <p className="mt-3 text-xs text-rose-600">{job.error}</p>}</div> : <div className="mt-5 flex min-h-32 flex-col items-center justify-center rounded-xl border border-dashed border-slate-200 text-center"><FlaskConical className="text-slate-300" size={22} /><p className="mt-2 text-xs font-semibold text-slate-500">No generation job in this session</p><p className="mt-1 text-[11px] text-slate-400">Run starter mode to create the first manifest.</p></div>}</div></div>
}
