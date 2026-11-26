import { useEffect, useState, type SubmitEvent } from 'react'
import { useNavigate, useParams } from 'react-router'

import { getErrorMessage, isNotFound } from '../api/client'
import { createJob, getJob, updateJob } from '../api/jobs'
import type { JobOffer, JobOfferUpdate } from '../api/types'
import { Button, ButtonLink } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { NotFoundMessage } from '../components/NotFoundMessage'
import { PageHeader } from '../components/PageHeader'
import { TextAreaField } from '../components/TextAreaField'
import { TextField } from '../components/TextField'

// Same limits as JobOfferBase in backend/app/schemas/job_offer.py
const TITLE_MIN_LENGTH = 3
const TITLE_MAX_LENGTH = 100
const COMPANY_MAX_LENGTH = 100
const DESCRIPTION_MIN_LENGTH = 20

// PATCH changes only the fields it receives; a new description makes the backend extract skills again
function changedFields(original: JobOffer, title: string, company: string | null, description: string): JobOfferUpdate {
  const changes: JobOfferUpdate = {}
  if (title !== original.title) changes.title = title
  if (company !== original.company) changes.company = company
  if (description !== original.description) changes.description = description
  return changes
}

// /jobs/new and /jobs/:id/edit
export function JobFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEdit = id !== undefined
  const [original, setOriginal] = useState<JobOffer | null>(null)
  const [loadError, setLoadError] = useState<unknown>(null)
  const [title, setTitle] = useState('')
  const [company, setCompany] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  useEffect(() => {
    if (id === undefined) {
      return
    }
    let ignore = false
    getJob(id).then(
      (job) => {
        if (ignore) return
        setOriginal(job)
        setTitle(job.title)
        setCompany(job.company ?? '')
        setDescription(job.description)
      },
      (err: unknown) => {
        if (!ignore) setLoadError(err)
      },
    )
    return () => {
      ignore = true
    }
  }, [id])

  // The form has noValidate: native validation bubbles come in the browser's language, not English
  function validationError(): string | null {
    if (title.trim().length < TITLE_MIN_LENGTH) {
      return `The title must be at least ${TITLE_MIN_LENGTH} characters.`
    }
    if (description.trim().length < DESCRIPTION_MIN_LENGTH) {
      return `The description must be at least ${DESCRIPTION_MIN_LENGTH} characters.`
    }
    return null
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    const problem = validationError()
    if (problem !== null) {
      setError(problem)
      return
    }
    setError(null)
    setPending(true)
    // An empty field means "no company": null clears it, while "" would be stored as a name
    const companyOrNull = company === '' ? null : company
    try {
      // Takes a few seconds: the backend extracts the skills and computes the embedding
      const saved =
        original === null
          ? await createJob({ title, company: companyOrNull, description })
          : await updateJob(original.id, changedFields(original, title, companyOrNull, description))
      navigate(`/jobs/${saved.id}`)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setPending(false)
    }
  }

  const pageTitle = isEdit ? 'Edit job offer' : 'Add job offer'

  if (isEdit && loadError !== null) {
    return (
      <div className="max-w-[760px]">
        <PageHeader title={pageTitle} />
        {isNotFound(loadError) ? (
          <NotFoundMessage
            message="This job offer was not found. It may have been deleted."
            to="/jobs"
            linkText="Back to job offers"
          />
        ) : (
          <ErrorBox>{getErrorMessage(loadError)}</ErrorBox>
        )}
      </div>
    )
  }
  if (isEdit && original === null) {
    return (
      <div className="max-w-[760px]">
        <PageHeader title={pageTitle} />
        <p className="text-[14px] text-navy-muted">Loading…</p>
      </div>
    )
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="max-w-[760px]">
      <PageHeader title={pageTitle} />
      {error && <ErrorBox>{error}</ErrorBox>}
      <TextField
        label="Title"
        required
        minLength={TITLE_MIN_LENGTH}
        maxLength={TITLE_MAX_LENGTH}
        placeholder="e.g. Junior Python Backend Developer"
        value={title}
        onChange={(event) => setTitle(event.target.value)}
      />
      <TextField
        label="Company (optional)"
        maxLength={COMPANY_MAX_LENGTH}
        value={company}
        onChange={(event) => setCompany(event.target.value)}
      />
      <TextAreaField
        label="Description"
        required
        minLength={DESCRIPTION_MIN_LENGTH}
        value={description}
        onChange={(event) => setDescription(event.target.value)}
      />
      <p className="mt-1.5 text-[13px] text-navy-muted">
        Paste the full text of the offer, including the requirements section.
      </p>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button type="submit" variant="primary" disabled={pending}>
          {pending ? 'Saving…' : 'Save offer'}
        </Button>
        <ButtonLink to={isEdit ? `/jobs/${id}` : '/jobs'} variant="quiet">
          Cancel
        </ButtonLink>
      </div>
    </form>
  )
}
