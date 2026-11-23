import { NextResponse } from 'next/server'
import { getLearningDomainCounts } from '@/lib/domain-queries'

export async function GET() {
  const result = await getLearningDomainCounts()

  if (result.error) {
    return NextResponse.json({ error: 'Unable to load learning domain counts.' }, { status: 500 })
  }

  return NextResponse.json({ data: result.data })
}
