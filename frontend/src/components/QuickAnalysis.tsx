import { useState } from 'react'
import { useNavigate } from 'react-router'

import { createAnalysis } from '../api/analyses'
import { getErrorMessage } from '../api/client'
import type { CvSummary, JobOfferSummary } from '../api/types'
import { formatDate } from '../format'
import { Button } from './Button'
import { Combobox } from './Combobox'
import { ErrorBox } from './ErrorBox'

type QuickAnalysisProps = {
  // Both newest first
  cvs: CvSummary[]
  jobs: JobOfferSummary[]
  // e.g. from "?cv=" on the Analyses page
  preselectedCvId?: string | null
}

// Quick analysis bar of Home and Analyses (.inline in the mock-up): pick a CV and an offer, then Analyze
export function QuickAnalysis({ cvs, jobs, preselectedCvId = null }: QuickAnalysisProps) {
  const navigate = useNavigate()
  // A link may point to a CV deleted since; then the newest CV is chosen, as on the offer view
  const [cvId, setCvId] = useState<string | null>(
    cvs.some((cv) => cv.id === preselectedCvId) ? preselectedCvId : (cvs[0]?.id ?? null),
  )
  const [offerId, setOfferId] = useState<string | null>(null)
  const [pending, setPending] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleAnalyze() {
    if (cvId === null || offerId === null) {
      return
    }
    setError(null)
    setPending(true)
    try {
      const analysis = await createAnalysis(cvId, offerId)
      navigate(`/analyses/${analysis.id}`)
    } catch (err) {
      // e.g. 422 when no dictionary skill was found in the offer
      setError(getErrorMessage(err))
      setPending(false)
    }
  }

  return (
    <div>
      {error && <ErrorBox>{error}</ErrorBox>}
      <div className="grid grid-cols-[minmax(0,1fr)_minmax(0,1fr)_auto] items-end gap-3 border-t-3 border-orange bg-paper p-3.5 max-[760px]:grid-cols-[minmax(0,1fr)]">
        <Combobox
          label="CV"
          placeholder={`Type to search ${cvs.length} CVs`}
          options={cvs.map((cv) => ({
            id: cv.id,
            title: cv.name,
            meta: formatDate(cv.created_at),
            searchText: cv.name,
          }))}
          selectedId={cvId}
          onSelect={setCvId}
        />
        <Combobox
          label="Job offer"
          placeholder={`Type to search ${jobs.length} offers`}
          options={jobs.map((job) => ({
            id: job.id,
            title: job.title,
            meta: job.company ? `${job.company} · ${formatDate(job.created_at)}` : formatDate(job.created_at),
            searchText: `${job.title} ${job.company ?? ''}`,
          }))}
          selectedId={offerId}
          onSelect={setOfferId}
        />
        <Button variant="primary" onClick={handleAnalyze} disabled={cvId === null || offerId === null || pending}>
          {pending ? 'Analyzing…' : 'Analyze'}
        </Button>
      </div>
      <p className="mt-1.5 text-[13px] text-navy-muted">
        Fastest way: open a job offer and press Analyze there; your newest CV is already selected.
      </p>
    </div>
  )
}
