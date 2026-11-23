import { readFile } from 'node:fs/promises'
import path from 'node:path'

export async function GET(request: Request) {
  const params = new URL(request.url).searchParams
  const mode = params.get('mode') === 'full' ? 'full' : 'starter'
  const file = params.get('file') ?? 'export-manifest.json'
  if (!/^[a-zA-Z0-9._-]+$/.test(file) || file.includes('..')) return Response.json({ error: 'Invalid artifact name.' }, { status: 400 })
  const artifact = path.join(process.cwd(), 'data', 'generated', `${mode}-export`, file)
  try {
    const body = await readFile(artifact)
    return new Response(body, { headers: { 'content-type': file.endsWith('.json') ? 'application/json' : 'text/plain', 'content-disposition': `attachment; filename="${file}"` } })
  } catch { return Response.json({ error: 'Artifact does not exist. Prepare the export bundle first.' }, { status: 404 }) }
}
