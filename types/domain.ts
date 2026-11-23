export type ID = string

export interface Learner { id: `LRN-${string}`; name: string; email: string; role: string; team: string; masteryScore: number; status: 'on-track' | 'needs-attention' | 'inactive'; lastActiveAt: string }
export interface Course { id: `CRS-${string}`; title: string; description: string; skillIds: string[]; durationMinutes: number; status: 'published' | 'draft' }
export interface Skill { id: `SKL-${string}`; name: string; category: string; level: 'Foundational' | 'Intermediate' | 'Advanced'; mastery: number; learnerCount: number }
export interface SkillPrerequisite { skillId: string; prerequisiteSkillId: string; strength: 'required' | 'recommended' }
export interface ContentItem { id: `CNT-${string}`; title: string; type: 'Course' | 'Article' | 'Lab' | 'Assessment'; durationMinutes: number; status: 'published' | 'draft'; completionRate: number }
export interface ContentSkill { contentId: string; skillId: string; relevance: number }
export interface Attempt { id: string; learnerId: string; contentId: string; attemptedAt: string; score: number; status: 'passed' | 'review' | 'failed' }
export interface AssessmentResult { learnerId: string; skillId: string; score: number; assessedAt: string; confidence: number }
export interface LearningPath { id: `PATH-${string}`; learnerId: string; title: string; progress: number; nextActivity: string; updatedAt: string }
export interface Recommendation { id: string; learnerId: string; contentId: string; skillId: string; reason: string; confidence: number; createdAt: string; outcome: RecommendationOutcome['status'] }
export interface RecommendationOutcome { recommendationId: string; status: 'accepted' | 'completed' | 'dismissed' | 'pending'; recordedAt?: string }
