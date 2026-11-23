import { NextResponse } from 'next/server'
import { spawn } from 'node:child_process'

export async function POST() { return execute(['baseline', '--mode', 'starter']) }
function execute(args: string[]) { return new Promise<Response>((resolve) => { const child = spawn('python', ['-m', 'scripts.data_pipeline.validator', ...args], { cwd: process.cwd() }); let output = ''; child.stdout.on('data', chunk => { output += chunk.toString() }); child.on('close', code => { try { resolve(NextResponse.json(JSON.parse(output), { status: code === 0 ? 200 : 500 })) } catch { resolve(NextResponse.json({ status: 'failed', error: output || 'Validator failed.' }, { status: 500 })) } }) }) }
