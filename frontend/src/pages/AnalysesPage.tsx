import { useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router'

import { deleteAnalysis, listAnalyses } from '../api/analyses'
import { getErrorMessage } from '../api/client'
import { listCvs } from '../api/cvs'
import { listJobs } from '../api/jobs'
import type { AnalysisSummary, CvSummary, JobOfferSummary } from '../api/types'
import { ErrorBox } from '../components/ErrorBox'
import { PageHeader } from '../components/PageHeader'
import { QuickAnalysis } from '../components/QuickAnalysis'
import { TextButton } from '../components/TextButton'
import { useConfirm } from '../confirm/useConfirm'
import { formatDate, formatPercent } from '../format'

type AnalysesData = {
  analyses: AnalysisSummary[]
  cvs: CvSummary[]
  jobs: JobOfferSummary[]
}

// .t in docs/design/screens-mock.html; CV and Date are hidden on narrow screens
const TH_CLASSES = 'border-b-3 border-navy pt-2 pr-2.5 pb-1.5 text-left text-[13px] font-medium text-navy-muted'
const TD_CLASSES = 'border-b border-dashed border-dash py-3 pr-2.5 align-top'
const NARROW_HIDDEN = 'max-[760px]:hidden'

export function AnalysesPage() {
  // "?cv=" comes from "Analyze with an offer" on the CV view
  const [searchParams] = useSearchParams()
  const preselectedCvId = searchParams.get('cv')
  const confirm = useConfirm()
  const [data, setData] = useState<AnalysesData | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)

  // The history shows names, so the analyses are joined here, on the client, with the CVs and offers
  const load = useCallback(
    () =>
      Promise.all([listAnalyses(), listCvs(), listJobs()]).then(([analyses, cvs, jobs]) =>
        setData({ analyses, cvs, jobs }),
      ),
    [],
  )

  useEffect(() => {
    load().catch((err: unknown) => setLoadError(getErrorMessage(err)))
  }, [load])

  async function handleDelete(analysis: AnalysisSummary) {
    // The backend deletes the cover letters of this analysis together with it
    const confirmed = await confirm({
      title: 'Delete analysis?',
      message: 'Delete this analysis? Its cover letters will be deleted too.',
      confirmLabel: 'Delete',
    })
    if (!confirmed) {
      return
    }
    setActionError(null)
    setDeleting(true)
    try {
      await deleteAnalysis(analysis.id)
      await load()
    } catch (err) {
      setActionError(getErrorMessage(err))
    } finally {
      setDeleting(false)
    }
  }

  const header = <PageHeader title="Analyses" />

  if (loadError) {
    return (
      <>
        {header}
        <ErrorBox>{loadError}</ErrorBox>
      </>
    )
  }
  if (data === null) {
    return (
      <>
        {header}
        <p className="text-[14px] text-navy-muted">Loading…</p>
      </>
    )
  }

  // Analyses are deleted together with their CV or offer, so every id is found
  const cvNames = new Map(data.cvs.map((cv) => [cv.id, cv.name]))
  const jobTitles = new Map(data.jobs.map((job) => [job.id, job.title]))

  return (
    <>
      {header}
      {/* The key resets the picked CV when "?cv=" changes while the page stays mounted */}
      <QuickAnalysis key={preselectedCvId} cvs={data.cvs} jobs={data.jobs} preselectedCvId={preselectedCvId} />
      <h2 className="mt-7 mb-1.5 text-[18px] font-bold">History</h2>
      {actionError && <ErrorBox>{actionError}</ErrorBox>}
      {data.analyses.length === 0 ? (
        <p className="text-[14px] text-navy-muted">No analyses yet. Pick a CV and a job offer above.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full border-collapse text-[15px]">
            <thead>
              <tr>
                <th className={TH_CLASSES}>Job offer</th>
                <th className={`${TH_CLASSES} ${NARROW_HIDDEN}`}>CV</th>
                <th className={`${TH_CLASSES} text-right`}>Coverage</th>
                <th className={`${TH_CLASSES} ${NARROW_HIDDEN}`}>Date</th>
                <th className={TH_CLASSES}>
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {data.analyses.map((analysis) => (
                <tr key={analysis.id}>
                  <td className={TD_CLASSES}>
                    <Link to={`/analyses/${analysis.id}`} className="font-bold underline">
                      {jobTitles.get(analysis.offer_id)}
                    </Link>
                  </td>
                  <td className={`${TD_CLASSES} ${NARROW_HIDDEN}`}>{cvNames.get(analysis.cv_id)}</td>
                  <td className={`${TD_CLASSES} text-right font-bold text-orange`}>
                    {formatPercent(analysis.score_skill)}
                  </td>
                  <td className={`${TD_CLASSES} whitespace-nowrap ${NARROW_HIDDEN}`}>
                    {formatDate(analysis.created_at)}
                  </td>
                  <td className={`${TD_CLASSES} text-right`}>
                    <TextButton onClick={() => handleDelete(analysis)} disabled={deleting}>
                      Delete
                    </TextButton>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </>
  )
}
