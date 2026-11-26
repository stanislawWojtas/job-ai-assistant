import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router'

import { listAnalyses } from '../api/analyses'
import { getErrorMessage } from '../api/client'
import { listCvs } from '../api/cvs'
import { listJobs } from '../api/jobs'
import type { AnalysisSummary, CvSummary, JobOfferSummary } from '../api/types'
import { ButtonLink } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { ListSidebar } from '../components/ListSidebar'
import { PageHeader } from '../components/PageHeader'
import { formatDate, formatPercent } from '../format'
import { JobDetail } from './JobDetail'

type SortOrder = 'newest' | 'best'

// score_skill is never below 0, so offers without an analysis sort after all analyzed ones
const NOT_ANALYZED_SCORE = -1

// Best analysis of every offer by score_skill
function bestAnalysisByOffer(analyses: AnalysisSummary[]): Map<string, AnalysisSummary> {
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

function MatchBadge({ analysis }: { analysis: AnalysisSummary | undefined }) {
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

export function JobsPage() {
  // The route is the only source of the selection; without an id the newest offer is shown
  const { id } = useParams()
  const navigate = useNavigate()
  const [jobs, setJobs] = useState<JobOfferSummary[] | null>(null)
  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([])
  const [cvs, setCvs] = useState<CvSummary[]>([])
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [sortOrder, setSortOrder] = useState<SortOrder>('newest')

  // Badges come from one GET /analyses joined with the offers here, on the client;
  // the CVs fill the picker next to the Analyze button
  const load = useCallback(
    () =>
      Promise.all([listJobs(), listAnalyses(), listCvs()]).then(([jobList, analysisList, cvList]) => {
        setJobs(jobList)
        setAnalyses(analysisList)
        setCvs(cvList)
      }),
    [],
  )

  useEffect(() => {
    load().catch((err: unknown) => setError(getErrorMessage(err)))
  }, [load])

  async function handleDeleted(): Promise<void> {
    // Reload before leaving the deleted offer's route, so "/jobs" never selects it again
    await load()
    navigate('/jobs')
  }

  const header = (
    <PageHeader
      title="Job offers"
      actions={
        <ButtonLink to="/jobs/new" variant="primary">
          Add offer
        </ButtonLink>
      }
    />
  )

  if (error) {
    return (
      <>
        {header}
        <ErrorBox>{error}</ErrorBox>
      </>
    )
  }
  if (jobs === null) {
    return (
      <>
        {header}
        <p className="text-[14px] text-navy-muted">Loading…</p>
      </>
    )
  }
  if (jobs.length === 0) {
    return (
      <>
        {header}
        <p className="mb-3">You have no job offers yet. Paste one to see how your CV matches it.</p>
        <ButtonLink to="/jobs/new" variant="primary">
          Add offer
        </ButtonLink>
      </>
    )
  }

  const selectedId = id ?? jobs[0].id
  const bestAnalyses = bestAnalysisByOffer(analyses)
  const bestScore = (job: JobOfferSummary) => bestAnalyses.get(job.id)?.score_skill ?? NOT_ANALYZED_SCORE
  const lowerQuery = query.toLowerCase()
  const matching = jobs.filter((job) => `${job.title} ${job.company ?? ''}`.toLowerCase().includes(lowerQuery))
  // The backend lists offers newest first; the sort is stable, so equal scores keep that order
  const visible = sortOrder === 'best' ? matching.toSorted((a, b) => bestScore(b) - bestScore(a)) : matching

  return (
    <>
      {header}
      <div className="grid grid-cols-[300px_minmax(0,1fr)] items-start gap-6 max-[760px]:grid-cols-[minmax(0,1fr)]">
        <ListSidebar
          query={query}
          onQueryChange={setQuery}
          searchLabel="Search offers"
          searchPlaceholder="Search title or company"
          countLabel={`${visible.length} of ${jobs.length}`}
          sortControl={
            <select
              aria-label="Sort offers"
              value={sortOrder}
              onChange={(event) => setSortOrder(event.target.value as SortOrder)}
              className="border border-dash bg-paper px-2 py-1.5 text-[14px]"
            >
              <option value="newest">Newest first</option>
              <option value="best">Best match first</option>
            </select>
          }
          items={visible.map((job) => ({
            id: job.id,
            to: `/jobs/${job.id}`,
            title: job.title,
            meta: `${job.company || 'No company'} · ${formatDate(job.created_at)}`,
            badge: <MatchBadge analysis={bestAnalyses.get(job.id)} />,
          }))}
          selectedId={selectedId}
          emptyText="No offer matches."
        />
        <section>
          {/* The key remounts the detail for every offer, which resets its state (open chip, errors) */}
          <JobDetail
            key={selectedId}
            id={selectedId}
            cvs={cvs}
            bestAnalysis={bestAnalyses.get(selectedId)}
            onDeleted={handleDeleted}
          />
        </section>
      </div>
    </>
  )
}
