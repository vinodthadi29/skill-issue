'use client'

import { GoogleButton } from '@/components/auth/google-button'
import { Button } from '@/components/ui/button'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Input } from '@/components/ui/input'
import { Label } from '@/components/ui/label'
import Link from 'next/link'
import { useRouter } from 'next/navigation'
import { useState } from 'react'

function messageFor(category: string) {
  if (category === 'weak_password') return 'Please choose a stronger password.'
  if (category === 'email_address_invalid') return 'Please use a valid email address.'
  if (category === 'rate_limit') return 'Too many attempts. Please wait a moment and try again.'
  if (category === 'already_registered') return 'That email is already registered. Try signing in instead.'
  if (category === 'provisioning_failure') return 'Your account could not be provisioned. Please try again after the workspace fix is applied.'
  return 'Unable to create the account. Please check your details and try again.'
}

export default function SignUpPage() {
  const router = useRouter()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    if (password !== repeat) { setError('Passwords do not match.'); return }
    setLoading(true)
    const response = await fetch('/api/auth/signup', { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify({ email, password }) })
    const result = await response.json().catch(() => ({ category: 'auth_failure' }))
    if (!response.ok) setError(messageFor(result.category))
    else router.push('/auth/sign-up-success')
    setLoading(false)
  }

  return (
    <main className="flex min-h-svh items-center justify-center bg-background px-6 py-12">
      <Card className="w-full max-w-md">
        <CardHeader>
          <div className="mb-4 grid size-10 place-items-center rounded-lg bg-primary font-semibold text-primary-foreground">S</div>
          <CardTitle className="editorial-display text-3xl">Create your account</CardTitle>
          <CardDescription>Start exploring your learning intelligence workspace.</CardDescription>
        </CardHeader>
        <CardContent>
          <div className="flex flex-col gap-5">
            <GoogleButton />
            <div className="flex items-center gap-3 text-xs text-muted-foreground"><span className="h-px flex-1 bg-border" /><span>or continue with email</span><span className="h-px flex-1 bg-border" /></div>
            <form onSubmit={submit} className="flex flex-col gap-5">
              <div className="grid gap-2"><Label htmlFor="email">Email</Label><Input id="email" type="email" autoComplete="email" required value={email} onChange={(event) => setEmail(event.target.value)} /></div>
              <div className="grid gap-2"><Label htmlFor="password">Password</Label><Input id="password" type="password" autoComplete="new-password" minLength={8} required value={password} onChange={(event) => setPassword(event.target.value)} /></div>
              <div className="grid gap-2"><Label htmlFor="repeat">Repeat password</Label><Input id="repeat" type="password" autoComplete="new-password" minLength={8} required value={repeat} onChange={(event) => setRepeat(event.target.value)} /></div>
              {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
              <Button type="submit" disabled={loading}>{loading ? 'Creating account…' : 'Create account'}</Button>
              <p className="text-center text-sm text-muted-foreground">Already registered? <Link className="font-medium text-foreground underline underline-offset-4" href="/auth/login">Sign in</Link></p>
            </form>
          </div>
        </CardContent>
      </Card>
    </main>
  )
}
