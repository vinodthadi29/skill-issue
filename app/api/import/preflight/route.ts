import { NextResponse } from 'next/server'
import { createClient } from '@/lib/supabase/server'

const requiredTables = {
  learners: ['id', 'learner_id', 'display_name', 'role', 'status'],
  courses: ['id', 'course_id', 'title', 'status'],
  skills: ['id', 'skill_id', 'name', 'status'],
  content_items: ['id', 'content_id', 'title', 'content_type', 'status'],
  attempts: ['id', 'attempt_id', 'learner_id', 'started_at'],
  assessment_results: ['id', 'attempt_id', 'skill_id', 'score'],
  learning_paths: ['id', 'path_id', 'learner_id', 'title'],
  recommendations: ['id', 'recommendation_id', 'learner_id', 'content_id', 'reason', 'confidence'],
} as const

export async function GET() {
  const supabase = await createClient()
  const checks = []
  for (const [table, columns] of Object.entries(requiredTables)) {
    const { error } = await supabase.from(table).select(columns.join(',')).limit(0)
    checks.push({ name: `table:${table}`, status: error ? 'unverified' : 'verified', detail: error ? 'The authenticated Data API query did not verify this projection.' : 'Required projection accepted.', errorCode: error?.code ?? null })
  }
  const verified = checks.filter((check) => check.status === 'verified').length
  return NextResponse.json({ status: verified === checks.length ? 'passed' : 'unverified', authentication: 'application client configured; user authentication and ownership are not asserted by this endpoint', dataApi: `${verified}/${checks.length} required projections verified`, target: 'connected Supabase project via NEXT_PUBLIC_SUPABASE_URL', rls: 'unverified: this endpoint does not bypass RLS and no cross-user test identities are assumed', checks, writesPerformed: false })
}
