import type { AnalysisSummary } from '../api/types'
import { formatPercent } from '../format'

// .badge and .badge.none from docs/design/screens-mock.html
export function MatchBadge({ analysis }: { analysis: AnalysisSummary | undefined }) {
  if (analysis === undefined) {
    return (
      <span className="border border-dashed border-dash bg-paper px-1.5 py-px font-mono text-[12px] font-medium whitespace-nowrap text-navy-muted">
        not analyzed
      </span>
    )
  }
  return (
    <span className="bg-orange px-1.5 py-px font-mono text-[12px] font-medium whitespace-nowrap text-white">
      {formatPercent(analysis.score_skill)}
    </span>
  )
}
