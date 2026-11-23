'use client'

import { createClient } from '@/lib/supabase/client'
import { useState } from 'react'

function safeNext(value: string | null | undefined) {
  return value?.startsWith('/') && !value.startsWith('//') ? value : '/dashboard'
}

export function GoogleButton({ next = '/dashboard' }: { next?: string }) {
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function continueWithGoogle() {
    setLoading(true)
    setError(null)
    const callback = new URL('/auth/callback', window.location.origin)
    callback.searchParams.set('next', safeNext(next))
    const configuredRedirect = process.env.NEXT_PUBLIC_DEV_SUPABASE_REDIRECT_URL
      ? new URL(process.env.NEXT_PUBLIC_DEV_SUPABASE_REDIRECT_URL)
      : null
    const configuredIsLocal = configuredRedirect?.hostname === 'localhost' || configuredRedirect?.hostname === '127.0.0.1'
    const redirectTo = configuredRedirect && (!configuredIsLocal || window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1')
      ? configuredRedirect
      : callback
    redirectTo.searchParams.set('next', safeNext(next))
    const { error: oauthError } = await createClient().auth.signInWithOAuth({
      provider: 'google',
      options: { redirectTo: redirectTo.toString() },
    })
    if (oauthError) {
      setError('Google sign-in is unavailable right now. Please use email and password or try again later.')
      setLoading(false)
    }
  }

  return <div className="grid gap-2"><button type="button" onClick={continueWithGoogle} disabled={loading} className="inline-flex h-9 w-full items-center justify-center gap-2 rounded-lg border border-border bg-background px-3 text-sm font-medium transition-colors hover:bg-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring disabled:pointer-events-none disabled:opacity-50"><svg aria-hidden="true" viewBox="0 0 24 24" className="size-4"><path fill="#4285F4" d="M21.35 12.27c0-.71-.06-1.4-.18-2.05H12v3.88h5.24a4.48 4.48 0 0 1-1.94 2.94v2.45h3.14c1.84-1.69 2.91-4.18 2.91-7.22Z"/><path fill="#34A853" d="M12 21.67c2.63 0 4.84-.87 6.45-2.36l-3.14-2.45c-.87.58-1.98.92-3.31.92-2.54 0-4.69-1.72-5.46-4.03H3.3v2.53A9.74 9.74 0 0 0 12 21.67Z"/><path fill="#FBBC05" d="M6.54 13.75a5.86 5.86 0 0 1 0-3.5V7.72H3.3a9.74 9.74 0 0 0 0 8.56l3.24-2.53Z"/><path fill="#EA4335" d="M12 6.22c1.43 0 2.72.49 3.73 1.45l2.8-2.8C16.84 3.2 14.63 2.33 12 2.33a9.74 9.74 0 0 0-8.7 5.39l3.24 2.53c.77-2.31 2.92-4.03 5.46-4.03Z"/></svg>{loading ? 'Connecting…' : 'Continue with Google'}</button>{error && <p role="alert" className="text-sm text-destructive">{error}</p>}</div>
}
