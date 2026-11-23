import { NextResponse } from 'next/server'
import { spawn } from 'node:child_process'

export async function POST(request: Request) {
  const body = await request.json().catch(() => ({})) as { mode?: string; k?: number }
  const mode = body.mode === 'full' ? 'full' : 'starter'
  const k = Number.isInteger(body.k) && (body.k as number) > 0 && (body.k as number) <= 20 ? body.k : 5
  return new Promise<Response>((resolve) => {
    const child = spawn('python', ['-m', 'scripts.data_pipeline.evaluation', '--mode', mode, '--k', String(k)], { cwd: process.cwd() })
    let output = ''; child.stdout.on('data', chunk => { output += chunk.toString() })
    child.on('close', code => { try { resolve(NextResponse.json(JSON.parse(output), { status: code === 0 ? 200 : 500 })) } catch { resolve(NextResponse.json({ status: 'failed', error: output || 'Evaluation failed.' }, { status: 500 })) } })
  })
}
