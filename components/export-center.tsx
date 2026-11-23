'use client'

import { useState } from 'react'
import { Download, FileArchive } from 'lucide-react'

type ExportResult = { status?: string; mode?: string; files?: string[]; error?: string; reused?: boolean; checksums?: Record<string, string> }

export function ExportCenter() {
  const [mode, setMode] = useState<'starter' | 'full'>('starter')
  const [result, setResult] = useState<ExportResult | null>(null)
  const [busy, setBusy] = useState(false)
  async function exportBundle() {
    setBusy(true); setResult(null)
    try { const response = await fetch('/api/exports', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ mode }) }); setResult(await response.json()) }
    catch (error) { setResult({ status: 'failed', error: error instanceof Error ? error.message : 'Export request failed.' }) }
    finally { setBusy(false) }
  }
  return <div className="rounded-xl border border-slate-200 bg-white p-5"><div className="flex items-center justify-between"><div><h3 className="text-sm font-semibold">Export center</h3><p className="mt-1 text-xs text-slate-400">Verified source bundle with separate ground truth and manifest checksums.</p></div><FileArchive size={18} className="text-indigo-500" /></div><div className="mt-4 flex flex-wrap gap-2"><select value={mode} onChange={event => setMode(event.target.value as 'starter' | 'full')} className="rounded-lg border border-slate-200 px-3 py-2 text-xs"><option value="starter">Starter</option><option value="full">Full</option></select><button onClick={exportBundle} disabled={busy} className="flex items-center gap-2 rounded-lg bg-[#18243a] px-3 py-2 text-xs font-semibold text-white disabled:opacity-50"><Download size={14} />{busy ? 'Preparing…' : 'Prepare export bundle'}</button></div>{result && <div className={`mt-3 rounded-lg p-3 text-xs ${result.status === 'failed' ? 'bg-rose-50 text-rose-700' : 'bg-emerald-50 text-emerald-700'}`}><p>{result.error ?? `${result.status}: ${result.files?.length ?? 0} files verified${result.reused ? ' and reused' : ' and created'}.`}</p>{result.status !== 'failed' && <a className="mt-2 inline-block font-semibold underline" href={`/api/exports/download?mode=${mode}&file=export-manifest.json`}>Download manifest</a>}</div>}</div>
}
