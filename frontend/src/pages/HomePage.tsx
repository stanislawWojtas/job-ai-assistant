import { useEffect, useState } from 'react'
import { Link } from 'react-router'

import { listAnalyses } from '../api/analyses'
import { getErrorMessage } from '../api/client'
import { getCv, listCvs } from '../api/cvs'
import { listJobs } from '../api/jobs'
import { getMySkills } from '../api/skills'
import type { AnalysisSummary, Cv, CvSummary, JobOfferSummary } from '../api/types'
import { bestAnalysisByOffer } from '../bestAnalysis'
import { ButtonLink } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { MatchBadge } from '../components/MatchBadge'
import { PageHeader } from '../components/PageHeader'
import { PaperSheet } from '../components/PaperSheet'
import { QuickAnalysis } from '../components/QuickAnalysis'
import { formatAnalysisCount, formatCount, formatDate, formatPercent } from '../format'

// Block sizes from docs/design/style-guide.md ("Home screen")
const RECENT_ANALYSIS_COUNT = 3
const RECENT_CV_COUNT = 3
const RECENT_JOB_COUNT = 5

type HomeData = {
  // All lists newest first, as the backend returns them
  cvs: CvSummary[]
  jobs: JobOfferSummary[]
  analyses: AnalysisSummary[]
  skillCount: number
  // Full documents of the newest CVs: the thumbnails need their text
  recentCvs: Cv[]
}

// Same as the list items of ListSidebar (.item in the mock-up)
const JOB_ITEM_CLASSES =
  'flex flex-col gap-0.5 border-b border-dashed border-dash py-2.5 pr-2.5 pl-[13px] hover:bg-[#f5f6fb]'

// .hrow in the mock-up: block title with a link to the full list
function BlockHeader({ title, to, linkText }: { title: string; to: string; linkText: string }) {
  return (
    <div className="mt-7.5 mb-2.5 flex items-baseline justify-between gap-3 border-b-3 border-navy pb-1.5">
      <h2 className="text-[18px] font-bold">{title}</h2>
      <Link to={to} className="text-[14px] font-bold text-orange">
        {linkText}
      </Link>
    </div>
  )
}

export function HomePage() {
  const [data, setData] = useState<HomeData | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    // Only existing endpoints: the counts and blocks are derived from the lists on the client
    let ignore = false
    Promise.all([listCvs(), listJobs(), listAnalyses(), getMySkills()])
      .then(([cvs, jobs, analyses, skills]) =>
        Promise.all(cvs.slice(0, RECENT_CV_COUNT).map((cv) => getCv(cv.id))).then((recentCvs) => ({
          cvs,
          jobs,
          analyses,
          skillCount: skills.length,
          recentCvs,
        })),
      )
      .then(
        (loaded) => {
          if (!ignore) setData(loaded)
        },
        (err: unknown) => {
          if (!ignore) setError(getErrorMessage(err))
        },
      )
    return () => {
      ignore = true
    }
  }, [])

  if (error) {
    return (
      <>
        <PageHeader title="Home" />
        <ErrorBox>{error}</ErrorBox>
      </>
    )
  }
  if (data === null) {
    return (
      <>
        <PageHeader title="Home" />
        <p className="text-[14px] text-navy-muted">Loading…</p>
      </>
    )
  }

  const { cvs, jobs, analyses, skillCount, recentCvs } = data
  const counts = [
    formatCount(cvs.length, 'CV', 'CVs'),
    formatCount(jobs.length, 'job offer', 'job offers'),
    formatAnalysisCount(analyses.length),
    `${formatCount(skillCount, 'skill', 'skills')} in your profile`,
  ].join(' · ')
  const header = <PageHeader title="Home" description={counts} />

  // Nothing can be analyzed without both a CV and an offer
  if (cvs.length === 0 || jobs.length === 0) {
    return (
      <>
        {header}
        <div className="border-t-3 border-orange bg-paper p-3.5">
          <p className="font-bold">Add a CV and a job offer to start</p>
          <div className="mt-3 flex flex-wrap gap-2">
            <ButtonLink to="/cvs/new" variant="primary">
              Add CV
            </ButtonLink>
            <ButtonLink to="/jobs/new">Add offer</ButtonLink>
          </div>
        </div>
      </>
    )
  }

  const cvNames = new Map(cvs.map((cv) => [cv.id, cv.name]))
  const jobsById = new Map(jobs.map((job) => [job.id, job]))
  const bestAnalyses = bestAnalysisByOffer(analyses)

  return (
    <>
      {header}
      <QuickAnalysis cvs={cvs} jobs={jobs} />

      <BlockHeader title="Recent analyses" to="/analyses" linkText="All analyses →" />
      {analyses.length === 0 && (
        <p className="text-[14px] text-navy-muted">No analyses yet. Pick a CV and a job offer above.</p>
      )}
      <div className="grid grid-cols-[repeat(3,minmax(0,1fr))] gap-4 max-[760px]:grid-cols-[minmax(0,1fr)]">
        {analyses.slice(0, RECENT_ANALYSIS_COUNT).map((analysis) => {
          const job = jobsById.get(analysis.offer_id)
          return (
            <Link
              key={analysis.id}
              to={`/analyses/${analysis.id}`}
              className="flex items-start gap-3.5 border border-dash bg-paper p-3.5 hover:border-orange"
            >
              <span className="text-[40px] leading-none font-bold tracking-[-0.03em] text-orange">
                {formatPercent(analysis.score_skill)}
              </span>
              <span className="flex flex-col gap-0.5">
                <b>{job?.title}</b>
                <span className="text-[13px] text-navy-muted">
                  {job?.company || 'No company'} · {cvNames.get(analysis.cv_id)}
                </span>
                <span className="text-[13px] text-navy-muted">{formatDate(analysis.created_at)}</span>
              </span>
            </Link>
          )
        })}
      </div>

      <div className="grid grid-cols-[minmax(0,1.2fr)_minmax(0,1fr)] gap-7 max-[760px]:grid-cols-[minmax(0,1fr)]">
        <div>
          <BlockHeader title="Recent CVs" to="/cvs" linkText="All CVs →" />
          <div className="grid grid-cols-[repeat(3,minmax(0,1fr))] gap-3.5 max-[760px]:grid-cols-[minmax(0,1fr)]">
            {recentCvs.map((cv) => (
              <Link key={cv.id} to={`/cvs/${cv.id}`} className="group flex flex-col gap-0.5">
                {/* The CV sheet scaled down with CSS (.thumb in the mock-up); hidden from screen readers,
                    the name below names the link */}
                <div
                  aria-hidden
                  className="mb-1.5 h-[200px] overflow-hidden border border-dash bg-paper group-hover:border-orange"
                >
                  <div className="w-[278%] origin-top-left scale-[0.36] [&>div]:max-w-none [&>div]:border-0 [&>div]:shadow-none">
                    <PaperSheet text={cv.content} isCv snippets={[]} />
                  </div>
                </div>
                <b>{cv.name}</b>
                <span className="text-[13px] text-navy-muted">{formatDate(cv.created_at)}</span>
              </Link>
            ))}
          </div>
        </div>
        <div>
          <BlockHeader title="Recent job offers" to="/jobs" linkText="All offers →" />
          <div className="border-t border-dash">
            {jobs.slice(0, RECENT_JOB_COUNT).map((job) => (
              <Link key={job.id} to={`/jobs/${job.id}`} className={JOB_ITEM_CLASSES}>
                <span className="flex items-baseline justify-between gap-2">
                  <b>{job.title}</b>
                  <MatchBadge analysis={bestAnalyses.get(job.id)} />
                </span>
                <span className="text-[13px] text-navy-muted">
                  {job.company || 'No company'} · {formatDate(job.created_at)}
                </span>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </>
  )
}
