import { NextResponse } from 'next/server'
import { execFile } from 'node:child_process'
import { promisify } from 'node:util'
const exec = promisify(execFile)

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({})) as { mode?: string }
  const mode = body.mode === 'full' ? 'full' : 'starter'
  try {
    const { stdout } = await exec('python', ['-m', 'scripts.data_pipeline.export_bundle', '--mode', mode], { cwd: process.cwd(), timeout: 600000, maxBuffer: 1024 * 1024 * 2 })
    return NextResponse.json(JSON.parse(stdout))
  } catch (error) {
    const message = error instanceof Error ? error.message : 'Export worker failed.'
    return NextResponse.json({ status: 'failed', mode, error: message, files: [] }, { status: 500 })
  }
}
