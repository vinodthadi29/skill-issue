import Link from 'next/link'
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card'

export default async function AuthErrorPage({ searchParams }: { searchParams: Promise<{ reason?: string }> }) {
  const { reason } = await searchParams
  const providerIssue = reason === 'access_denied' ? 'Google sign-in was cancelled. You can try again or use email and password.' : 'The authentication provider could not complete sign-in. Please try again or use email and password.'
  return <main className="flex min-h-svh items-center justify-center bg-background px-6 py-12"><Card className="w-full max-w-md"><CardHeader><CardTitle className="editorial-display text-3xl">Sign-in was not completed</CardTitle></CardHeader><CardContent className="flex flex-col gap-4 text-sm text-muted-foreground"><p>{providerIssue}</p><Link className="font-medium text-foreground underline underline-offset-4" href="/auth/login">Return to sign in</Link></CardContent></Card></main>
}
