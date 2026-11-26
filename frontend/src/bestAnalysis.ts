import type { AnalysisSummary } from './api/types'

// Best analysis of every offer by score_skill
export function bestAnalysisByOffer(analyses: AnalysisSummary[]): Map<string, AnalysisSummary> {
  const best = new Map<string, AnalysisSummary>()
  for (const analysis of analyses) {
    const current = best.get(analysis.offer_id)
    // The list is newest first, so on equal scores the newer analysis stays
    if (current === undefined || analysis.score_skill > current.score_skill) {
      best.set(analysis.offer_id, analysis)
    }
  }
  return best
}
