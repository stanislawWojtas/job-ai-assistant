import { useCallback, useEffect, useState } from 'react'
import { useNavigate, useParams } from 'react-router'

import { listAnalyses } from '../api/analyses'
import { getErrorMessage } from '../api/client'
import { listCvs } from '../api/cvs'
import type { AnalysisSummary, CvSummary } from '../api/types'
import { ButtonLink } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { ListSidebar } from '../components/ListSidebar'
import { PageHeader } from '../components/PageHeader'
import { formatAnalysisCount, formatDate } from '../format'
import { CvDetail } from './CvDetail'

function countAnalysesByCv(analyses: AnalysisSummary[]): Map<string, number> {
  const counts = new Map<string, number>()
  for (const analysis of analyses) {
    counts.set(analysis.cv_id, (counts.get(analysis.cv_id) ?? 0) + 1)
  }
  return counts
}

export function CvsPage() {
  // The route is the only source of the selection; without an id the newest CV is shown
  const { id } = useParams()
  const navigate = useNavigate()
  const [cvs, setCvs] = useState<CvSummary[] | null>(null)
  const [analyses, setAnalyses] = useState<AnalysisSummary[]>([])
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')

  // Analysis counts come from one GET /analyses joined with the CVs here, on the client
  const load = useCallback(
    () =>
      Promise.all([listCvs(), listAnalyses()]).then(([cvList, analysisList]) => {
        setCvs(cvList)
        setAnalyses(analysisList)
      }),
    [],
  )

  useEffect(() => {
    load().catch((err: unknown) => setError(getErrorMessage(err)))
  }, [load])

  async function handleDeleted(): Promise<void> {
    // Reload before leaving the deleted CV's route, so "/cvs" never selects it again
    await load()
    navigate('/cvs')
  }

  const header = (
    <PageHeader
      title="My CVs"
      actions={
        <ButtonLink to="/cvs/new" variant="primary">
          Add CV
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
  if (cvs === null) {
    return (
      <>
        {header}
        <p className="text-[14px] text-navy-muted">Loading…</p>
      </>
    )
  }
  if (cvs.length === 0) {
    return (
      <>
        {header}
        <p className="mb-3">You have no CVs yet. Add one to match it with job offers.</p>
        <ButtonLink to="/cvs/new" variant="primary">
          Add CV
        </ButtonLink>
      </>
    )
  }

  const selectedId = id ?? cvs[0].id
  const analysisCounts = countAnalysesByCv(analyses)
  const visible = cvs.filter((cv) => cv.name.toLowerCase().includes(query.toLowerCase()))

  return (
    <>
      {header}
      <div className="grid grid-cols-[300px_minmax(0,1fr)] items-start gap-6 max-[760px]:grid-cols-[minmax(0,1fr)]">
        <ListSidebar
          query={query}
          onQueryChange={setQuery}
          searchLabel="Search CVs"
          searchPlaceholder="Search by name"
          countLabel={`${visible.length} of ${cvs.length} · newest first`}
          items={visible.map((cv) => ({
            id: cv.id,
            to: `/cvs/${cv.id}`,
            title: cv.name,
            meta: `${formatDate(cv.created_at)} · ${formatAnalysisCount(analysisCounts.get(cv.id) ?? 0)}`,
          }))}
          selectedId={selectedId}
          emptyText="No CV matches."
        />
        <section>
          {/* The key remounts the detail for every CV, which resets its state (open chip, errors) */}
          <CvDetail
            key={selectedId}
            id={selectedId}
            analysisCount={analysisCounts.get(selectedId) ?? 0}
            onDeleted={handleDeleted}
          />
        </section>
      </div>
    </>
  )
}
