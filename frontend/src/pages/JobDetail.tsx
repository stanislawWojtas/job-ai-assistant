import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router'

import { createAnalysis } from '../api/analyses'
import { getErrorMessage, isNotFound } from '../api/client'
import { deleteJob, getJob } from '../api/jobs'
import type { AnalysisSummary, CvSummary, JobOffer } from '../api/types'
import { Button, ButtonLink } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { NotFoundMessage } from '../components/NotFoundMessage'
import { PaperSheet } from '../components/PaperSheet'
import { SkillChips } from '../components/SkillChips'
import { useConfirm } from '../confirm/useConfirm'
import { formatDate, formatPercent } from '../format'

type JobDetailProps = {
  id: string
  // Newest first, so the first one is preselected
  cvs: CvSummary[]
  bestAnalysis: AnalysisSummary | undefined
  onDeleted: () => Promise<void>
}

// Right column of the job offer screen
export function JobDetail({ id, cvs, bestAnalysis, onDeleted }: JobDetailProps) {
  const navigate = useNavigate()
  const confirm = useConfirm()
  const [job, setJob] = useState<JobOffer | null>(null)
  const [loadError, setLoadError] = useState<unknown>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [openSkill, setOpenSkill] = useState<string | null>(null)
  const [cvId, setCvId] = useState(cvs.length > 0 ? cvs[0].id : '')
  const [pending, setPending] = useState<'analyze' | 'delete' | null>(null)

  useEffect(() => {
    // Ignores a response that arrives after the user has already left this offer
    let ignore = false
    getJob(id).then(
      (data) => {
        if (!ignore) setJob(data)
      },
      (err: unknown) => {
        if (!ignore) setLoadError(err)
      },
    )
    return () => {
      ignore = true
    }
  }, [id])

  if (loadError !== null) {
    return isNotFound(loadError) ? (
      <NotFoundMessage
        message="This job offer was not found. It may have been deleted."
        to="/jobs"
        linkText="Back to job offers"
      />
    ) : (
      <ErrorBox>{getErrorMessage(loadError)}</ErrorBox>
    )
  }
  if (job === null) {
    return <p className="text-[14px] text-navy-muted">Loading…</p>
  }

  const skills = job.extracted_skills ?? []
  const openEvidence = skills.find((skill) => skill.skill === openSkill)?.evidence ?? []

  const handleAnalyze = async () => {
    setActionError(null)
    setPending('analyze')
    try {
      const analysis = await createAnalysis(cvId, job.id)
      navigate(`/analyses/${analysis.id}`)
    } catch (err) {
      // e.g. 422 when no dictionary skill was found in the offer
      setActionError(getErrorMessage(err))
      setPending(null)
    }
  }

  const handleDelete = async () => {
    // The backend deletes the analyses of this offer together with it
    const confirmed = await confirm({
      title: 'Delete job offer?',
      message: `Delete "${job.title}"? Analyses of this offer will be deleted too.`,
      confirmLabel: 'Delete',
    })
    if (!confirmed) {
      return
    }
    setActionError(null)
    setPending('delete')
    try {
      await deleteJob(job.id)
      await onDeleted()
    } catch (err) {
      setActionError(getErrorMessage(err))
      setPending(null)
    }
  }

  return (
    <>
      {actionError && <ErrorBox>{actionError}</ErrorBox>}
      <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-[26px] leading-[1.15] font-bold">{job.title}</h2>
          <div className="text-[14px] text-navy-muted">
            {job.company || 'No company'} · added {formatDate(job.created_at)} ·{' '}
            {bestAnalysis === undefined ? (
              'not analyzed yet'
            ) : (
              <>
                best match <b className="text-orange">{formatPercent(bestAnalysis.score_skill)}</b> (
                <Link to={`/analyses/${bestAnalysis.id}`} className="text-navy underline">
                  open analysis
                </Link>
                )
              </>
            )}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {cvs.length === 0 ? (
            <ButtonLink to="/cvs/new">Add a CV first</ButtonLink>
          ) : (
            // .run in the mock-up: the CV picker joined with the Analyze button
            <span className="inline-flex flex-wrap">
              <select
                aria-label="CV to analyze"
                value={cvId}
                onChange={(event) => setCvId(event.target.value)}
                className="min-h-[42px] max-w-[220px] border border-orange bg-paper px-3 py-2.5 text-[14px]"
              >
                {cvs.map((cv) => (
                  <option key={cv.id} value={cv.id}>
                    {cv.name}
                  </option>
                ))}
              </select>
              <Button variant="primary" onClick={handleAnalyze} disabled={pending !== null}>
                {pending === 'analyze' ? 'Analyzing…' : 'Analyze'}
              </Button>
            </span>
          )}
          <ButtonLink to={`/jobs/${job.id}/edit`} variant="quiet">
            Edit
          </ButtonLink>
          <Button variant="quiet" onClick={handleDelete} disabled={pending !== null}>
            Delete
          </Button>
        </div>
      </div>
      <SkillChips
        kind="offer"
        hint="Detected skills · weight from the offer section · click to highlight"
        emptyText="No skills from the dictionary were found in this offer."
        skills={skills}
        openSkill={openSkill}
        onToggle={(skill) => setOpenSkill(skill === openSkill ? null : skill)}
      />
      <PaperSheet text={job.description} isCv={false} snippets={openEvidence.map((evidence) => evidence.snippet)}>
        <div className="text-[24px] leading-[1.15] font-bold">{job.title}</div>
        <div className="mb-4 text-navy-muted">{job.company}</div>
      </PaperSheet>
    </>
  )
}
