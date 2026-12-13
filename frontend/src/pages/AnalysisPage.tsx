import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import { deleteAnalysis, getAnalysis } from '../api/analyses'
import { getErrorMessage, isNotFound } from '../api/client'
import { listCvs } from '../api/cvs'
import { listJobs } from '../api/jobs'
import type { Analysis, CvSummary, JobOfferSummary, MatchedSkill, MissingSkill } from '../api/types'
import { ErrorBox } from '../components/ErrorBox'
import { NotFoundMessage } from '../components/NotFoundMessage'
import { TextButton } from '../components/TextButton'
import { useConfirm } from '../confirm/useConfirm'
import { formatCount, formatDate, formatScore, offerWeightLabel, sectionLabel } from '../format'
import { CoverLetterPanel } from './CoverLetterPanel'

type LoadedAnalysis = {
  analysis: Analysis
  // Found by id in the lists; the backend deletes analyses together with their CV or offer
  cv: CvSummary | undefined
  job: JobOfferSummary | undefined
}

type SkillRow = {
  skill: string
  weight: number
  evidence: string
}

// Only the first evidence line is shown: the columns are narrow
function matchedEvidence(skill: MatchedSkill): string {
  const [evidence] = skill.cv_evidence
  switch (skill.source) {
    case 'cv':
      return `CV · ${sectionLabel(evidence.section)}: “${evidence.snippet}”`
    case 'implied':
      // The evidence of an implied skill is the CV line of the skill it follows from
      return `Implied by your CV: “${evidence.snippet}”`
    case 'profile':
      return 'From your skill profile'
  }
}

function matchedRow(skill: MatchedSkill): SkillRow {
  return { skill: skill.skill, weight: skill.w_req, evidence: matchedEvidence(skill) }
}

function missingRow(skill: MissingSkill): SkillRow {
  const [evidence] = skill.offer_evidence
  return {
    skill: skill.skill,
    weight: skill.w_req,
    evidence: `Offer · ${sectionLabel(evidence.section)}: “${evidence.snippet}”`,
  }
}

type SkillSectionProps = {
  title: string
  description: string
  // Full class names, so that Tailwind finds them in the source
  colorClasses: string
  rows: SkillRow[]
}

// .sec and .sk in docs/design/screens-mock.html
function SkillSection({ title, description, colorClasses, rows }: SkillSectionProps) {
  return (
    <section className={`border-t-3 bg-paper px-3 pt-2.5 pb-1 ${colorClasses}`}>
      <h2 className="text-[18px] font-bold">
        {title} · {rows.length}
      </h2>
      <p className="mt-0.5 mb-2 text-[13px] text-navy-muted">{description}</p>
      {rows.length === 0 && <p className="py-2 text-[14px] text-navy">Nothing here.</p>}
      {rows.map((row) => (
        <div key={row.skill} className="border-b border-dashed border-dash py-2 text-[14px] text-navy">
          <div className="flex items-baseline justify-between gap-2">
            <b>{row.skill}</b>
            <span className="font-mono text-[12px] font-medium whitespace-nowrap text-orange">
              {offerWeightLabel(row.weight)}
            </span>
          </div>
          <div className="text-[13px] text-navy-muted">{row.evidence}</div>
        </div>
      ))}
    </section>
  )
}

function AnalysisResult({ id }: { id: string }) {
  const navigate = useNavigate()
  const confirm = useConfirm()
  const [data, setData] = useState<LoadedAnalysis | null>(null)
  const [loadError, setLoadError] = useState<unknown>(null)
  const [actionError, setActionError] = useState<string | null>(null)
  const [deleting, setDeleting] = useState(false)

  useEffect(() => {
    // The lists give the names for the header and are fetched in parallel with the analysis
    let ignore = false
    Promise.all([getAnalysis(id), listCvs(), listJobs()]).then(
      ([analysis, cvs, jobs]) => {
        if (ignore) return
        setData({
          analysis,
          cv: cvs.find((cv) => cv.id === analysis.cv_id),
          job: jobs.find((job) => job.id === analysis.offer_id),
        })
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
        message="This analysis was not found. It may have been deleted."
        to="/analyses"
        linkText="Back to analyses"
      />
    ) : (
      <ErrorBox>{getErrorMessage(loadError)}</ErrorBox>
    )
  }
  if (data === null) {
    return <p className="text-[14px] text-navy-muted">Loading…</p>
  }

  const { analysis, cv, job } = data
  // The NLP module decides the source; the frontend only splits the list by it
  const matched = analysis.matched_skills.filter((skill) => skill.source === 'cv')
  const hints = analysis.matched_skills.filter((skill) => skill.source !== 'cv')

  const handleDelete = async () => {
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
      navigate('/analyses')
    } catch (err) {
      setActionError(getErrorMessage(err))
      setDeleting(false)
    }
  }

  return (
    <>
      {actionError && <ErrorBox>{actionError}</ErrorBox>}
      <div className="grid grid-cols-[auto_minmax(0,1fr)_auto] items-start gap-7 max-[760px]:grid-cols-[minmax(0,1fr)]">
        <div>
          <div className="text-[clamp(64px,10vw,104px)] leading-[0.9] font-bold tracking-[-0.04em] text-orange">
            {formatScore(analysis.score_final)}
          </div>
          <div className="text-[14px] text-navy-muted">final score</div>
        </div>
        <div>
          <h1 className="pt-2 text-[30px] leading-[1.1] font-bold">
            <Link to={`/jobs/${analysis.offer_id}`} className="hover:underline">
              {job?.title}
            </Link>
          </h1>
          <div className="text-[14px] text-navy-muted">
            {job?.company || 'No company'} · CV “
            <Link to={`/cvs/${analysis.cv_id}`} className="underline">
              {cv?.name}
            </Link>
            ” · {formatDate(analysis.created_at)}
          </div>
          <div className="text-[14px] text-navy-muted">
            {analysis.matched_skills.length} of{' '}
            {formatCount(
              analysis.matched_skills.length + analysis.missing_skills.length,
              'requirement',
              'requirements',
            )}{' '}
            covered · skill score {formatScore(analysis.score_skill)} · semantic similarity{' '}
            {formatScore(analysis.score_semantic)}
          </div>
        </div>
        <div className="pt-3">
          <TextButton onClick={handleDelete} disabled={deleting}>
            Delete analysis
          </TextButton>
        </div>
      </div>
      <div className="mt-6.5 grid grid-cols-[repeat(3,minmax(0,1fr))] gap-6 max-[760px]:grid-cols-[minmax(0,1fr)]">
        <SkillSection
          title="Matched"
          description="Written in this CV"
          colorClasses="border-navy text-navy"
          rows={matched.map(matchedRow)}
        />
        <SkillSection
          title="Hints"
          description="You have it, but this CV does not say so"
          colorClasses="border-navy-muted text-navy-muted"
          rows={hints.map(matchedRow)}
        />
        <SkillSection
          title="Missing"
          description="Not in your CV or skill profile"
          colorClasses="border-orange text-orange"
          rows={analysis.missing_skills.map(missingRow)}
        />
      </div>
      <CoverLetterPanel analysisId={analysis.id} />
    </>
  )
}

// /analyses/:id, the only screen on grid paper (see AppLayout)
export function AnalysisPage() {
  // Always set on this route
  const { id = '' } = useParams()
  // The key remounts the result for every analysis, which resets its state (letter, errors)
  return <AnalysisResult key={id} id={id} />
}
