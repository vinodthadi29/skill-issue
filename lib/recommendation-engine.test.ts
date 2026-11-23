import { describe, expect, it } from 'vitest'
import { calculateMastery, generateRecommendations, validatePrerequisiteGraph } from './recommendation-engine'

const cutoff = '2026-01-10T00:00:00.000Z'

describe('recommendation engine', () => {
  it('uses only historical evidence and exposes confidence', () => {
    const result = calculateMastery('SKL-1', [{ skillId: 'SKL-1', score: 40, assessedAt: '2026-01-01T00:00:00Z' }, { skillId: 'SKL-1', score: 100, assessedAt: '2026-02-01T00:00:00Z' }], cutoff)
    expect(result.evidenceCount).toBe(1)
    expect(result.mastery).toBeLessThan(0.5)
    expect(result.confidence).toBeGreaterThan(0)
  })
  it('detects cyclic prerequisites', () => expect(validatePrerequisiteGraph([{ skillId: 'B', prerequisiteSkillId: 'A', minimumMastery: 70 }, { skillId: 'A', prerequisiteSkillId: 'B', minimumMastery: 70 }])).toBe(false))
  it('excludes a high-scoring item when prerequisites are unmet', () => {
    const result = generateRecommendations({ learnerId: 'LRN-1', decisionAt: cutoff, targetSkills: ['ADV'], evidence: [{ skillId: 'BASE', score: 20, assessedAt: '2026-01-01T00:00:00Z' }], prerequisites: [{ skillId: 'ADV', prerequisiteSkillId: 'BASE', minimumMastery: 70 }], candidates: [{ contentId: 'CNT-ADV', skillId: 'ADV', difficulty: 1, relevance: 1, objectivePriority: 1 }, { contentId: 'CNT-INTRO', skillId: 'ADV', difficulty: 0.1, relevance: 0.4, objectivePriority: 0.4, introductory: true }] })
    expect(result.ranked.some(item => item.contentId === 'CNT-ADV')).toBe(false)
    expect(result.exclusions.some(item => item.reasonCode === 'PREREQUISITE_UNMET')).toBe(true)
  })
  it('supports cold start and no eligible content', () => {
    const result = generateRecommendations({ learnerId: 'LRN-1', decisionAt: cutoff, targetSkills: ['SKL-1'], evidence: [], prerequisites: [], candidates: [{ contentId: 'CNT-1', skillId: 'SKL-1', difficulty: 0.1, relevance: 0.8, objectivePriority: 0.8, introductory: true }] })
    expect(result.ranked[0].reasonCodes).toContain('COLD_START_FOUNDATION')
    const empty = generateRecommendations({ learnerId: 'LRN-1', decisionAt: cutoff, targetSkills: [], evidence: [], prerequisites: [], candidates: [] })
    expect(empty.exclusions[0].reasonCode).toBe('NO_ELIGIBLE_CONTENT')
  })
})
