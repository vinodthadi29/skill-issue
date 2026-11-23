export const FORMULA_VERSION = 'mastery-ewma-v1'
export const RULE_VERSION = 'recommendation-rules-v1'

export type Evidence = { skillId: string; score: number; assessedAt: string; valid?: boolean }
export type SkillNode = { skillId: string; prerequisiteSkillId: string; minimumMastery: number }
export type Candidate = { contentId: string; skillId: string; difficulty: number; relevance: number; objectivePriority: number; introductory?: boolean; completed?: boolean; available?: boolean; format?: string }
export type RecommendationInput = { learnerId: string; decisionAt: string; evidence: Evidence[]; prerequisites: SkillNode[]; candidates: Candidate[]; targetSkills: string[]; formatPreferences?: string[] }
export type Mastery = { skillId: string; mastery: number | null; confidence: number; evidenceCount: number; evidence: Evidence[] }
export type RankedCandidate = Candidate & { rankingPosition: number; score: number; scoreComponents: Record<string, number>; reasonCodes: string[]; prerequisiteChecks: Array<{ prerequisiteSkillId: string; required: number; actual: number | null; satisfied: boolean }> }
export type Decision = { learnerId: string; decisionAt: string; evidenceCutoff: string; formulaVersion: string; ruleVersion: string; mastery: Mastery[]; ranked: RankedCandidate[]; exclusions: Array<{ contentId: string; reasonCode: string; reason: string }> }

const clamp = (value: number, min = 0, max = 1) => Math.min(max, Math.max(min, value))
const daysBetween = (newer: number, older: number) => Math.max(0, (newer - older) / 86400000)

export function calculateMastery(skillId: string, evidence: Evidence[], cutoff: string): Mastery {
  const cutoffMs = Date.parse(cutoff)
  const eligible = evidence.filter(item => item.skillId === skillId && item.valid !== false && Number.isFinite(item.score) && item.score >= 0 && item.score <= 100 && Date.parse(item.assessedAt) <= cutoffMs).sort((a, b) => Date.parse(a.assessedAt) - Date.parse(b.assessedAt))
  if (!eligible.length) return { skillId, mastery: null, confidence: 0, evidenceCount: 0, evidence: [] }
  const latest = Date.parse(cutoff)
  const weighted = eligible.map(item => ({ item, weight: Math.exp(-0.035 * daysBetween(latest, Date.parse(item.assessedAt))) }))
  const weightTotal = weighted.reduce((sum, value) => sum + value.weight, 0)
  const mastery = weighted.reduce((sum, value) => sum + (value.item.score / 100) * value.weight, 0) / weightTotal
  return { skillId, mastery: Math.round(mastery * 10000) / 10000, confidence: Math.round((1 - Math.exp(-eligible.length / 3)) * 10000) / 10000, evidenceCount: eligible.length, evidence: eligible }
}

export function validatePrerequisiteGraph(edges: SkillNode[]) {
  const graph = new Map<string, string[]>()
  for (const edge of edges) graph.set(edge.skillId, [...(graph.get(edge.skillId) ?? []), edge.prerequisiteSkillId])
  const visiting = new Set<string>(), visited = new Set<string>()
  const visit = (node: string): boolean => { if (visiting.has(node)) return false; if (visited.has(node)) return true; visiting.add(node); for (const parent of graph.get(node) ?? []) if (!visit(parent)) return false; visiting.delete(node); visited.add(node); return true }
  return [...graph.keys()].every(visit)
}

export function generateRecommendations(input: RecommendationInput): Decision {
  if (!validatePrerequisiteGraph(input.prerequisites)) throw new Error('Prerequisite graph contains a cycle')
  const skills = [...new Set([...input.targetSkills, ...input.prerequisites.flatMap(edge => [edge.skillId, edge.prerequisiteSkillId]), ...input.evidence.map(item => item.skillId)])]
  const mastery = skills.map(skillId => calculateMastery(skillId, input.evidence, input.decisionAt))
  const bySkill = new Map(mastery.map(item => [item.skillId, item]))
  const exclusions: Decision['exclusions'] = []
  const eligible: RankedCandidate[] = []
  for (const candidate of input.candidates) {
    if (candidate.available === false) { exclusions.push({ contentId: candidate.contentId, reasonCode: 'UNAVAILABLE', reason: 'Content is not currently available.' }); continue }
    if (candidate.completed) { exclusions.push({ contentId: candidate.contentId, reasonCode: 'ALREADY_COMPLETED', reason: 'Learner has already completed this content.' }); continue }
    const checks = input.prerequisites.filter(edge => edge.skillId === candidate.skillId).map(edge => { const actual = bySkill.get(edge.prerequisiteSkillId)?.mastery ?? null; return { prerequisiteSkillId: edge.prerequisiteSkillId, required: edge.minimumMastery / 100, actual, satisfied: actual !== null && actual >= edge.minimumMastery / 100 } })
    if (checks.some(check => !check.satisfied) && !candidate.introductory) { exclusions.push({ contentId: candidate.contentId, reasonCode: 'PREREQUISITE_UNMET', reason: 'Mandatory prerequisite mastery is below the required threshold.' }); continue }
    const targetMastery = bySkill.get(candidate.skillId)?.mastery
    const gap = targetMastery === null || targetMastery === undefined ? 1 : 1 - targetMastery
    const difficultyFit = targetMastery === null || targetMastery === undefined ? (candidate.introductory ? 1 : 0.35) : 1 - Math.abs(candidate.difficulty - targetMastery)
    const recencyAvoidance = candidate.completed ? 0 : 1
    const preference = input.formatPreferences?.length && candidate.format ? (input.formatPreferences.includes(candidate.format) ? 1 : 0) : 0.5
    const scoreComponents = { skillGap: gap, difficultyFit: clamp(difficultyFit), relevance: clamp(candidate.relevance), objectivePriority: clamp(candidate.objectivePriority), recencyAvoidance, formatPreference: preference }
    const score = 0.35 * scoreComponents.skillGap + 0.2 * scoreComponents.difficultyFit + 0.2 * scoreComponents.relevance + 0.15 * scoreComponents.objectivePriority + 0.05 * scoreComponents.recencyAvoidance + 0.05 * scoreComponents.formatPreference
    const reasonCodes = [gap > 0.35 ? 'SKILL_GAP' : 'DIFFICULTY_MATCH', ...(checks.every(check => check.satisfied) ? ['PREREQUISITES_SATISFIED'] : []), ...(targetMastery !== null && targetMastery !== undefined && targetMastery < 0.6 ? ['REVIEW_AFTER_LOW_SCORE'] : []), ...(targetMastery === null || targetMastery === undefined ? ['COLD_START_FOUNDATION'] : [])]
    eligible.push({ ...candidate, rankingPosition: 0, score: Math.round(score * 10000) / 10000, scoreComponents, reasonCodes, prerequisiteChecks: checks })
  }
  eligible.sort((a, b) => b.score - a.score || a.contentId.localeCompare(b.contentId))
  eligible.forEach((item, index) => { item.rankingPosition = index + 1 })
  if (!eligible.length && !exclusions.some(item => item.reasonCode === 'NO_ELIGIBLE_CONTENT')) exclusions.push({ contentId: '', reasonCode: 'NO_ELIGIBLE_CONTENT', reason: 'No content passed availability, completion and prerequisite checks.' })
  return { learnerId: input.learnerId, decisionAt: input.decisionAt, evidenceCutoff: input.decisionAt, formulaVersion: FORMULA_VERSION, ruleVersion: RULE_VERSION, mastery, ranked: eligible, exclusions }
}
