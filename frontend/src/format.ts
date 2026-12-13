// en-GB gives "25 Nov 2026" as in the mock-up (and "Sept" for September)
const DATE_FORMAT: Intl.DateTimeFormatOptions = { day: 'numeric', month: 'short', year: 'numeric' }

// Same thresholds as OFFER_SECTION_WEIGHTS in backend/app/core/constants.py, highest first.
// Weight 0 (benefits) never reaches the frontend: the extractor drops those skills
const OFFER_WEIGHT_LABELS: [number, string][] = [
  [2.0, 'required'],
  [1.5, 'responsibility'],
  [1.0, 'nice to have'],
]
const LOWEST_OFFER_WEIGHT_LABEL = 'mentioned'

// The score is relative (for comparing offers), not a share of the offer, so it is not shown as a percentage
const SCORE_DECIMALS = 2

export function formatDate(isoDate: string): string {
  return new Date(isoDate).toLocaleDateString('en-GB', DATE_FORMAT)
}

export function formatScore(score: number): string {
  return score.toFixed(SCORE_DECIMALS)
}

export function formatCount(count: number, singular: string, plural: string): string {
  return `${count} ${count === 1 ? singular : plural}`
}

export function formatAnalysisCount(count: number): string {
  return `${count} ${count === 1 ? 'analysis' : 'analyses'}`
}

export function offerWeightLabel(weight: number): string {
  return OFFER_WEIGHT_LABELS.find(([minWeight]) => weight >= minWeight)?.[1] ?? LOWEST_OFFER_WEIGHT_LABEL
}

// Backend section names are identifiers such as "nice_to_have"; shown as "Nice to have"
export function sectionLabel(section: string): string {
  const words = section.replaceAll('_', ' ')
  return words.charAt(0).toUpperCase() + words.slice(1)
}
