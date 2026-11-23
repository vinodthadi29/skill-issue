import Link from 'next/link'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'

export default function SignUpSuccessPage() { return <main className="flex min-h-svh items-center justify-center bg-background px-6 py-12"><Card className="w-full max-w-md"><CardHeader><CardTitle className="editorial-display text-3xl">Check your inbox</CardTitle><CardDescription>Your account is almost ready.</CardDescription></CardHeader><CardContent className="flex flex-col gap-4 text-sm text-muted-foreground"><p>Use the confirmation link in your email to activate your account, then return here to sign in.</p><Link className="font-medium text-foreground underline underline-offset-4" href="/auth/login">Back to sign in</Link></CardContent></Card></main> }
