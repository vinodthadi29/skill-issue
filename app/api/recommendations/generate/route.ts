import { NextResponse } from 'next/server'
import { createClient } from '@/lib/supabase/server'
import { generateRecommendations, type RecommendationInput } from '@/lib/recommendation-engine'

export async function POST(request: Request) {
  const supabase = await createClient()
  const { data: { user } } = await supabase.auth.getUser()
  if (!user) return NextResponse.json({ error: 'Authentication required.' }, { status: 401 })
  const input = await request.json() as RecommendationInput
  if (!input?.learnerId || !input.decisionAt) return NextResponse.json({ error: 'learnerId and decisionAt are required.' }, { status: 400 })
  let decision
  try { decision = generateRecommendations(input) } catch (error) { return NextResponse.json({ error: error instanceof Error ? error.message : 'Invalid recommendation request.' }, { status: 400 }) }
  const { data: run, error: runError } = await supabase.from('recommendation_decision_runs').insert({ learner_id: decision.learnerId, decision_at: decision.decisionAt, evidence_cutoff: decision.evidenceCutoff, rule_version: decision.ruleVersion, formula_version: decision.formulaVersion }).select('id').single()
  if (runError || !run) return NextResponse.json({ error: runError?.message ?? 'Unable to persist recommendation run.' }, { status: 500 })
  const decisions = decision.ranked.map(item => ({ run_id: run.id, learner_id: decision.learnerId, content_id: item.contentId, skill_id: item.skillId, ranking_position: item.rankingPosition, score: item.score, score_components: item.scoreComponents, reason_codes: item.reasonCodes, prerequisite_checks: item.prerequisiteChecks, evidence_snapshot: { mastery: decision.mastery.filter(mastery => mastery.skillId === item.skillId) } }))
  const exclusions = decision.exclusions.map(item => ({ run_id: run.id, content_id: item.contentId || null, reason_code: item.reasonCode, reason: item.reason }))
  const [decisionInsert, exclusionInsert] = await Promise.all([supabase.from('recommendation_decisions').insert(decisions), supabase.from('recommendation_candidate_exclusions').insert(exclusions)])
  if (decisionInsert.error || exclusionInsert.error) return NextResponse.json({ error: decisionInsert.error?.message ?? exclusionInsert.error?.message ?? 'Unable to persist recommendation details.' }, { status: 500 })
  return NextResponse.json({ runId: run.id, decision })
}
