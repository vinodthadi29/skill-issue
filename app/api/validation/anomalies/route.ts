import { NextResponse } from 'next/server'
import { spawn } from 'node:child_process'
export async function POST() { return new Promise<Response>((resolve) => { const child = spawn('python', ['-m', 'scripts.data_pipeline.validator', 'anomalies'], { cwd: process.cwd() }); let output = ''; child.stdout.on('data', (chunk: Buffer) => { output += chunk.toString() }); child.on('close', (code: number | null) => { try { resolve(NextResponse.json(JSON.parse(output), { status: code === 0 ? 200 : 500 })) } catch { resolve(NextResponse.json({ status: 'failed', error: output }, { status: 500 })) } }) }) }
