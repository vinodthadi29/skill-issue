import { execFile } from 'node:child_process'
import { mkdir, readFile, writeFile } from 'node:fs/promises'
import path from 'node:path'
import { promisify } from 'node:util'

const execFileAsync = promisify(execFile)
const jobsDir = path.join(process.cwd(), 'data', 'generated', '.jobs')

type Job = { jobId: string; status: 'queued' | 'running' | 'succeeded' | 'failed'; mode: 'starter' | 'full'; seed: number; startedAt?: string; finishedAt?: string; counts?: Record<string, number>; checksums?: Record<string, string>; error?: string }

async function saveJob(job: Job) { await mkdir(jobsDir, { recursive: true }); await writeFile(path.join(jobsDir, `${job.mode}.json`), JSON.stringify(job, null, 2)) }
async function loadJob(mode: 'starter' | 'full') { try { return JSON.parse(await readFile(path.join(jobsDir, `${mode}.json`), 'utf8')) as Job } catch { return null } }

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({})) as { mode?: string; seed?: number }
  const mode = body.mode === 'full' ? 'full' : 'starter'; const seed = Number.isInteger(body.seed) ? body.seed as number : 20261022
  const jobId = `${mode}-${seed}-${Date.now()}`
  await saveJob({ jobId, status: 'running', mode, seed, startedAt: new Date().toISOString() })
  try {
    const { stdout } = await execFileAsync('python', ['-m', 'scripts.data_pipeline', 'generate', '--mode', mode, '--seed', String(seed)], { cwd: process.cwd(), maxBuffer: 1024 * 1024 * 8, timeout: mode === 'full' ? 600000 : 120000 })
    const manifest = JSON.parse(stdout); const job: Job = { jobId, status: 'succeeded', mode, seed, startedAt: new Date().toISOString(), finishedAt: new Date().toISOString(), counts: manifest.counts, checksums: manifest.checksums }
    await saveJob(job); return Response.json({ ...job, manifest: `/api/data-lab/generate?mode=${mode}` })
  } catch (error) {
    const job: Job = { jobId, status: 'failed', mode, seed, finishedAt: new Date().toISOString(), error: error instanceof Error ? error.message : 'Worker failed.' }; await saveJob(job)
    return Response.json(job, { status: 500 })
  }
}

export async function GET(request: Request) {
  const mode = new URL(request.url).searchParams.get('mode') === 'full' ? 'full' : 'starter'; const job = await loadJob(mode)
  if (!job) return Response.json({ status: 'not_generated', mode }, { status: 404 })
  return Response.json(job)
}
