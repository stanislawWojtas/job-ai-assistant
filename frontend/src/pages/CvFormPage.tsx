import { useEffect, useState, type SubmitEvent } from 'react'
import { useNavigate, useParams } from 'react-router'

import { getErrorMessage, isNotFound } from '../api/client'
import { createCv, getCv, updateCv, uploadCv } from '../api/cvs'
import type { Cv, CvUpdate } from '../api/types'
import { Button, ButtonLink } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { NotFoundMessage } from '../components/NotFoundMessage'
import { PageHeader } from '../components/PageHeader'
import { TextAreaField } from '../components/TextAreaField'
import { TextField } from '../components/TextField'

type CvSource = 'text' | 'pdf'

const SOURCE_TABS: [CvSource, string][] = [
  ['text', 'Paste text'],
  ['pdf', 'Upload PDF'],
]

// Same limits as CVDocumentBase in backend/app/schemas/cv.py
const NAME_MAX_LENGTH = 100
const CONTENT_MIN_LENGTH = 50

// PATCH changes only the fields it receives; new content makes the backend extract skills again
function changedFields(original: Cv, name: string, content: string): CvUpdate {
  const changes: CvUpdate = {}
  if (name !== original.name) changes.name = name
  if (content !== original.content) changes.content = content
  return changes
}

// /cvs/new (pasted text or a PDF) and /cvs/:id/edit (name and text)
export function CvFormPage() {
  const { id } = useParams()
  const navigate = useNavigate()
  const isEdit = id !== undefined
  const [original, setOriginal] = useState<Cv | null>(null)
  const [loadError, setLoadError] = useState<unknown>(null)
  const [name, setName] = useState('')
  const [content, setContent] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [source, setSource] = useState<CvSource>('text')
  const [error, setError] = useState<string | null>(null)
  const [pending, setPending] = useState(false)

  useEffect(() => {
    if (id === undefined) {
      return
    }
    let ignore = false
    getCv(id).then(
      (cv) => {
        if (ignore) return
        setOriginal(cv)
        setName(cv.name)
        setContent(cv.content)
      },
      (err: unknown) => {
        if (!ignore) setLoadError(err)
      },
    )
    return () => {
      ignore = true
    }
  }, [id])

  function save(): Promise<Cv> {
    if (original !== null) {
      return updateCv(original.id, changedFields(original, name, content))
    }
    if (source === 'pdf' && file !== null) {
      return uploadCv(name, file)
    }
    return createCv({ name, content })
  }

  async function handleSubmit(event: SubmitEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setPending(true)
    try {
      // Takes a few seconds: the backend extracts the skills and computes the embedding
      const saved = await save()
      navigate(`/cvs/${saved.id}`)
    } catch (err) {
      // 413 and 422 carry a readable detail from the backend (file too large, scan without text)
      setError(getErrorMessage(err))
    } finally {
      setPending(false)
    }
  }

  const title = isEdit ? 'Edit CV' : 'Add CV'

  if (isEdit && loadError !== null) {
    return (
      <div className="max-w-[760px]">
        <PageHeader title={title} />
        {isNotFound(loadError) ? (
          <NotFoundMessage message="This CV was not found. It may have been deleted." to="/cvs" linkText="Back to my CVs" />
        ) : (
          <ErrorBox>{getErrorMessage(loadError)}</ErrorBox>
        )}
      </div>
    )
  }
  if (isEdit && original === null) {
    return (
      <div className="max-w-[760px]">
        <PageHeader title={title} />
        <p className="text-[14px] text-navy-muted">Loading…</p>
      </div>
    )
  }

  const contentField = (
    <TextAreaField
      label="CV text"
      labelHidden={!isEdit}
      required
      minLength={CONTENT_MIN_LENGTH}
      value={content}
      onChange={(event) => setContent(event.target.value)}
    />
  )

  return (
    <form onSubmit={handleSubmit} className="max-w-[760px]">
      <PageHeader title={title} />
      {error && <ErrorBox>{error}</ErrorBox>}
      <TextField
        label="Name"
        required
        maxLength={NAME_MAX_LENGTH}
        placeholder="e.g. CV backend v3"
        value={name}
        onChange={(event) => setName(event.target.value)}
      />
      {isEdit ? (
        contentField
      ) : (
        <>
          <div className="mt-3.5 flex border-b border-navy">
            {SOURCE_TABS.map(([value, label]) => (
              <button
                key={value}
                type="button"
                aria-pressed={source === value}
                onClick={() => setSource(value)}
                className={`-mr-px cursor-pointer border border-b-0 border-navy px-4 py-2 font-bold ${source === value ? 'bg-navy text-white' : 'bg-paper'}`}
              >
                {label}
              </button>
            ))}
          </div>
          {/* Only the field of the active tab is rendered, so "required" applies to that one alone */}
          {source === 'text' ? (
            contentField
          ) : (
            <label className="mt-3.5 block cursor-pointer border border-dashed border-navy px-4 py-[34px] text-center">
              <b className="block">Choose a PDF file</b>
              <span className="text-[13px] text-navy-muted">PDF with a text layer (not a scan) · max 5 MB</span>
              <input
                type="file"
                accept="application/pdf"
                required
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
                className="mx-auto mt-3 block text-[14px]"
              />
            </label>
          )}
        </>
      )}
      <div className="mt-3 flex flex-wrap gap-2">
        <Button type="submit" variant="primary" disabled={pending}>
          {pending ? 'Saving…' : 'Save CV'}
        </Button>
        <ButtonLink to={isEdit ? `/cvs/${id}` : '/cvs'} variant="quiet">
          Cancel
        </ButtonLink>
      </div>
    </form>
  )
}
