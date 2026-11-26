import { useEffect, useState } from 'react'

import { getErrorMessage, isNotFound } from '../api/client'
import { deleteCv, getCv } from '../api/cvs'
import type { Cv } from '../api/types'
import { Button, ButtonLink } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { NotFoundMessage } from '../components/NotFoundMessage'
import { PaperSheet } from '../components/PaperSheet'
import { SkillChips } from '../components/SkillChips'
import { useConfirm } from '../confirm/useConfirm'
import { formatAnalysisCount, formatDate } from '../format'

type CvDetailProps = {
  id: string
  analysisCount: number
  onDeleted: () => Promise<void>
}

// Right column of the CV screen
export function CvDetail({ id, analysisCount, onDeleted }: CvDetailProps) {
  const confirm = useConfirm()
  const [cv, setCv] = useState<Cv | null>(null)
  const [loadError, setLoadError] = useState<unknown>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [openSkill, setOpenSkill] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    // Ignores a response that arrives after the user has already left this CV
    let ignore = false
    getCv(id).then(
      (data) => {
        if (!ignore) setCv(data)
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
      <NotFoundMessage message="This CV was not found. It may have been deleted." to="/cvs" linkText="Back to my CVs" />
    ) : (
      <ErrorBox>{getErrorMessage(loadError)}</ErrorBox>
    )
  }
  if (cv === null) {
    return <p className="text-[14px] text-navy-muted">Loading…</p>
  }

  const skills = cv.extracted_skills ?? []
  const openEvidence = skills.find((skill) => skill.skill === openSkill)?.evidence ?? []

  const handleDelete = async () => {
    // The backend deletes the analyses of this CV together with it
    const confirmed = await confirm({
      title: 'Delete CV?',
      message: `Delete "${cv.name}"? Analyses based on this CV will be deleted too.`,
      confirmLabel: 'Delete',
    })
    if (!confirmed) {
      return
    }
    setActionError(null)
    setDeleting(true)
    try {
      await deleteCv(cv.id)
      await onDeleted()
    } catch (err) {
      setActionError(getErrorMessage(err))
      setDeleting(false)
    }
  }

  return (
    <>
      {actionError && <ErrorBox>{actionError}</ErrorBox>}
      <div className="mb-3 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-[26px] leading-[1.15] font-bold">{cv.name}</h2>
          <div className="text-[14px] text-navy-muted">
            Added {formatDate(cv.created_at)} · used in {formatAnalysisCount(analysisCount)}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          {/* Analyses preselects this CV; the offer is picked there */}
          <ButtonLink to={`/analyses?cv=${cv.id}`} variant="primary">
            Analyze with an offer
          </ButtonLink>
          <ButtonLink to={`/cvs/${cv.id}/edit`} variant="quiet">
            Edit
          </ButtonLink>
          <Button variant="quiet" onClick={handleDelete} disabled={deleting}>
            Delete
          </Button>
        </div>
      </div>
      <SkillChips
        kind="cv"
        hint="Detected skills · click to highlight the line in the CV"
        emptyText="No skills from the dictionary were found in this CV."
        skills={skills}
        openSkill={openSkill}
        onToggle={(skill) => setOpenSkill(skill === openSkill ? null : skill)}
      />
      <PaperSheet text={cv.content} isCv snippets={openEvidence.map((evidence) => evidence.snippet)} />
    </>
  )
}
