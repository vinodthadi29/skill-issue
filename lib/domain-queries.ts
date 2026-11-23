import { createClient } from '@/lib/supabase/server'

const countableTables = ['learners', 'skills', 'content_items', 'attempts', 'recommendations'] as const
export type LearningDomainCounts = Record<(typeof countableTables)[number], number>

export async function getLearningDomainCounts(): Promise<{ data: LearningDomainCounts | null; error: Error | null }> {
  const supabase = await createClient()
  const results = await Promise.all(
    countableTables.map(async (table) => {
      const { count, error } = await supabase.from(table).select('id', { count: 'exact', head: true })
      return { table, count: count ?? 0, error }
    }),
  )
  const failed = results.find((result) => result.error)

  if (failed?.error) {
    return { data: null, error: new Error(`Unable to count ${failed.table}: ${failed.error.message}`) }
  }

  return {
    data: Object.fromEntries(results.map(({ table, count }) => [table, count])) as LearningDomainCounts,
    error: null,
  }
}
