import { Analytics } from '@vercel/analytics/next'
import type { Metadata, Viewport } from 'next'
import './globals.css'
import { AppShell } from '@/components/app-shell'
export const metadata: Metadata = { title: { default: 'Skill Issue · Learning intelligence', template: '%s · Skill Issue' }, description: 'Explainable learning intelligence for every skill issue.', generator: 'v0.app' }
export const viewport: Viewport = { colorScheme: 'dark light', themeColor: '#F6F4EE', userScalable: false }
export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) { return <html lang="en"><body className="antialiased"><AppShell>{children}</AppShell>{process.env.NODE_ENV === 'production' && <Analytics />}</body></html> }
