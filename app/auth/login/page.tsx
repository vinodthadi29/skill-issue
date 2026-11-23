'use client'

import { createClient } from '@/lib/supabase/client'
import { GoogleButton } from '@/components/auth/google-button'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import Link from 'next/link'
import { useRouter, useSearchParams } from 'next/navigation'
import { useState } from 'react'

function messageFor(error: unknown) {
  const { code, status } = (error ?? {}) as { code?: string; status?: number }
  if (code === 'email_not_confirmed') return 'Please confirm your email address before signing in.'
  if (code === 'invalid_credentials') return 'Invalid email or password.'
  if (code === 'over_request_rate_limit' || status === 429) return 'Too many attempts. Please wait a moment and try again.'
  return 'Something went wrong. Please try again.'
}

export default function LoginPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError(null)
    const { error: authError } = await createClient().auth.signInWithPassword({ email, password })
    if (authError) setError(messageFor(authError))
    else router.push(searchParams.get('next') ?? '/dashboard')
    setLoading(false)
  }

  return (
    <main className="flex min-h-svh items-center justify-center bg-background px-6 py-12">
      <Card className="w-full max-w-md">
        <CardHeader>
          <div className="mb-4 grid size-10 place-items-center rounded-lg bg-primary font-semibold text-primary-foreground">S</div>
          <CardTitle className="editorial-display text-3xl">Welcome back</CardTitle>
          <CardDescription>Sign in to continue to Skill Issue intelligence.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col gap-5">
            <GoogleButton next={searchParams.get('next') ?? '/dashboard'} />
            <div className="flex items-center gap-3 text-xs text-muted-foreground"><span className="h-px flex-1 bg-border" /><span>or continue with email</span><span className="h-px flex-1 bg-border" /></div>
            <form onSubmit={submit} className="flex flex-col gap-5">
              <div className="grid gap-2"><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></div>
              <div className="grid gap-2"><Label htmlFor="password">Password</Label><Input id="password" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} /></div>
              {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
              <Button type="submit" disabled={loading}>{loading ? 'Signing in…' : 'Sign in'}</Button>
              <p className="text-center text-sm text-muted-foreground">New here? <Link className="font-medium text-foreground underline underline-offset-4" href="/auth/sign-up">Create an account</Link></p>
            </form>
          </div>
        </CardContent>
      </Card>
    </main>
  )
}
