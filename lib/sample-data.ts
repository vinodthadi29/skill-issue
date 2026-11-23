import type { Recommendation } from '@/types/domain'

export const masteryTrend = [
  { month: 'Jan', mastery: 58, target: 62 }, { month: 'Feb', mastery: 61, target: 64 },
  { month: 'Mar', mastery: 63, target: 66 }, { month: 'Apr', mastery: 68, target: 69 },
  { month: 'May', mastery: 71, target: 72 }, { month: 'Jun', mastery: 74, target: 75 },
]
export const outcomeData = [
  { name: 'Completed', value: 48, fill: 'var(--color-completed)' }, { name: 'Accepted', value: 29, fill: 'var(--color-accepted)' },
  { name: 'Pending', value: 16, fill: 'var(--color-pending)' }, { name: 'Dismissed', value: 7, fill: 'var(--color-dismissed)' },
]
export const recentRecommendations: Recommendation[] = [
  { id: 'REC-000421', learnerId: 'LRN-000184', contentId: 'CNT-000092', skillId: 'SKL-000014', reason: 'Closes a prerequisite gap in SQL joins', confidence: 94, createdAt: '12 min ago', outcome: 'accepted' },
  { id: 'REC-000420', learnerId: 'LRN-000077', contentId: 'CNT-000031', skillId: 'SKL-000008', reason: 'Builds on recent Python assessment', confidence: 89, createdAt: '28 min ago', outcome: 'completed' },
  { id: 'REC-000419', learnerId: 'LRN-000203', contentId: 'CNT-000118', skillId: 'SKL-000021', reason: 'Reinforces low-confidence concept', confidence: 87, createdAt: '1 hr ago', outcome: 'pending' },
  { id: 'REC-000418', learnerId: 'LRN-000042', contentId: 'CNT-000067', skillId: 'SKL-000011', reason: 'Recommended after prerequisite check', confidence: 82, createdAt: '2 hrs ago', outcome: 'dismissed' },
]
export const navGroups = [
  { label: 'Workspace', items: [{ label: 'Overview', href: '/dashboard', icon: 'LayoutDashboard' }, { label: 'Learners', href: '/learners', icon: 'Users' }, { label: 'Recommendations', href: '/recommendations', icon: 'Sparkles' }] },
  { label: 'Learning intelligence', items: [{ label: 'Skills', href: '/skills', icon: 'Network' }, { label: 'Content library', href: '/content', icon: 'LibraryBig' }, { label: 'Learning paths', href: '/learning-paths', icon: 'Route' }] },
  { label: 'Quality & research', items: [{ label: 'Data lab', href: '/data-lab', icon: 'FlaskConical' }, { label: 'Anomalies', href: '/anomalies', icon: 'TriangleAlert' }, { label: 'Evaluation', href: '/evaluation', icon: 'BadgeCheck' }] },
  { label: 'System', items: [{ label: 'Administration', href: '/admin', icon: 'Settings2' }] },
]
