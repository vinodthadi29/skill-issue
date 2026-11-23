import { createClient } from '@/lib/supabase/server'
import { NextRequest, NextResponse } from 'next/server'

function publicOrigin(request: NextRequest) {
  const forwardedHost = request.headers.get('x-forwarded-host')?.split(',')[0]?.trim()
  const forwardedProto = request.headers.get('x-forwarded-proto')?.split(',')[0]?.trim() || 'https'
  if (forwardedHost && !/^localhost(?::\d+)?$/i.test(forwardedHost)) return `${forwardedProto}://${forwardedHost}`

  const configuredHost = process.env.VERCEL_PROJECT_PRODUCTION_URL || process.env.VERCEL_URL
  if (configuredHost && !/^localhost(?::\d+)?$/i.test(configuredHost)) return `https://${configuredHost}`

  return request.nextUrl.origin
}

export async function GET(request: NextRequest) {
  const { searchParams } = request.nextUrl
  const origin = publicOrigin(request)
  const code = searchParams.get('code')
  const providerError = searchParams.get('error')
  const next = searchParams.get('next')
  if (providerError) return NextResponse.redirect(new URL(`/auth/error?reason=${encodeURIComponent(providerError)}`, origin))
  const safeNext = next?.startsWith('/') && !next.startsWith('//') ? next : '/dashboard'
  if (code) {
    const { error } = await (await createClient()).auth.exchangeCodeForSession(code)
    if (!error) return NextResponse.redirect(new URL(safeNext, origin))
  }
  return NextResponse.redirect(new URL('/auth/error', origin))
}
