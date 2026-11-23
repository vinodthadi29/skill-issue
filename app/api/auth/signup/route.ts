import { NextResponse } from 'next/server'
import { createClient } from '@/lib/supabase/server'

function categoryFor(error: { code?: string; status?: number; message?: string }) {
  if (error.code === 'weak_password') return 'weak_password'
  if (error.code === 'email_address_invalid') return 'email_address_invalid'
  if (error.code === 'over_email_send_rate_limit' || error.status === 429) return 'rate_limit'
  if (error.code === 'user_already_exists' || error.code === 'email_exists') return 'already_registered'
  if (error.code === 'unexpected_failure' || error.code === 'database_error' || /trigger|conflict|unique|learner/i.test(error.message ?? '')) return 'provisioning_failure'
  return 'auth_failure'
}

export async function POST(request: Request) {
  const body = await request.json().catch(() => null) as { email?: string; password?: string } | null
  if (!body?.email || !body.password) return NextResponse.json({ category: 'invalid_request' }, { status: 400 })
  const supabase = await createClient()
  const { error } = await supabase.auth.signUp({
    email: body.email,
    password: body.password,
    options: { emailRedirectTo: process.env.NEXT_PUBLIC_DEV_SUPABASE_REDIRECT_URL ?? new URL('/auth/callback', request.url).toString() },
  })
  if (error) {
    const category = categoryFor(error)
    console.error('[v0] signup_failed', { category, code: error.code ?? 'unknown', status: error.status ?? null })
    return NextResponse.json({ category }, { status: error.status === 429 ? 429 : 400 })
  }
  return NextResponse.json({ ok: true })
}
