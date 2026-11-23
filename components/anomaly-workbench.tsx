'use client'

import { useState } from 'react'
import { AlertTriangle, CheckCircle2, Loader2, Play, RotateCcw } from 'lucide-react'

type Finding = { fixture_id?: string; issue_type?: string; detector?: string; passed?: boolean; actual_result?: string; related_record_ids?: string[]; diagnostics?: string }

export function AnomalyWorkbench() {
  const [findings, setFindings] = useState<Finding[]>([])
  const [running, setRunning] = useState(false)
  async function runChecks() {
    setRunning(true)
    try {
      const response = await fetch('/api/validation/anomalies', { method: 'POST' })
      const payload = await response.json()
      setFindings(payload.fixtures ?? payload.findings ?? [])
    } finally { setRunning(false) }
  }
  const passed = findings.filter(item => item.passed).length
  return <section className="rounded-sm border border-border bg-card">
    <div className="flex flex-col gap-4 border-b border-border p-5 sm:flex-row sm:items-start sm:justify-between">
      <div><p className="text-[10px] font-semibold uppercase tracking-[0.16em] text-primary">Mutation and detect</p><h3 className="editorial-display mt-1 text-2xl font-semibold">Executable anomaly workbench</h3><p className="mt-1 max-w-2xl text-sm text-muted-foreground">Run clean baselines and deliberate mutations against the active detectors.</p></div>
      <button onClick={runChecks} disabled={running} className="inline-flex items-center justify-center gap-2 rounded-sm bg-primary px-3.5 py-2.5 text-xs font-semibold text-primary-foreground disabled:opacity-60">{running ? <Loader2 className="animate-spin" size={14} /> : <Play size={14} />} {running ? 'Running checks' : 'Run all checks'}</button>
    </div>
    <div className="grid gap-3 border-b border-border p-5 sm:grid-cols-3"><div><p className="text-xs text-muted-foreground">Checks executed</p><p className="mt-1 text-2xl font-semibold">{findings.length || '—'}</p></div><div><p className="text-xs text-muted-foreground">Passed</p><p className="mt-1 text-2xl font-semibold text-[#4d7658]">{findings.length ? passed : '—'}</p></div><div><p className="text-xs text-muted-foreground">Detector mode</p><p className="mt-1 text-sm font-semibold">mutation-and-detect</p></div></div>
    <div className="divide-y divide-border">{findings.length === 0 ? <div className="p-10 text-center"><AlertTriangle className="mx-auto text-muted-foreground" size={22} /><p className="mt-3 text-sm font-medium">No run recorded</p><p className="mt-1 text-xs text-muted-foreground">Run the executable fixtures to populate findings.</p></div> : findings.map((finding, index) => <div key={`${finding.fixture_id ?? finding.issue_type}-${index}`} className="flex flex-col gap-3 p-4 sm:flex-row sm:items-start sm:justify-between"><div className="flex gap-3"><span className={`mt-0.5 grid size-7 place-items-center rounded-full ${finding.passed ? 'bg-[#dfe9df] text-[#42664a]' : 'bg-amber-50 text-amber-700'}`}>{finding.passed ? <CheckCircle2 size={15} /> : <AlertTriangle size={15} />}</span><div><p className="text-sm font-semibold">{finding.issue_type ?? finding.detector ?? 'Detector result'}</p><p className="mt-1 text-xs text-muted-foreground">{finding.actual_result ?? finding.diagnostics ?? 'No diagnostic detail returned.'}</p></div></div><span className="text-[11px] text-muted-foreground">{finding.related_record_ids?.join(', ') || 'No related records'}</span></div>)}</div>
    {findings.length > 0 && <div className="flex items-center justify-between border-t border-border px-5 py-3"><span className="text-xs text-muted-foreground">Results are generated from the current detector version.</span><button onClick={runChecks} className="inline-flex items-center gap-1 text-xs font-semibold text-primary"><RotateCcw size={13} /> Rerun</button></div>}
  </section>
}
