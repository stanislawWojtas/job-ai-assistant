import { useEffect, useState } from 'react'

import { getErrorMessage } from '../api/client'
import { deleteCoverLetter, generateCoverLetter, listCoverLetters, updateCoverLetter } from '../api/coverLetters'
import type { CoverLetter } from '../api/types'
import { Button } from '../components/Button'
import { ErrorBox } from '../components/ErrorBox'
import { TextAreaField } from '../components/TextAreaField'
import { useConfirm } from '../confirm/useConfirm'
import { formatDate } from '../format'

// How long the Copy button says "Copied"
const COPIED_MESSAGE_MS = 2000
// About the 220px of the mock-up's letter field
const LETTER_ROWS = 12
const COPY_FAILED_MESSAGE = 'Copying failed. Select the text and copy it by hand.'

type PendingAction = 'generate' | 'save' | 'delete'

function editedLabel(letter: CoverLetter): string {
  return letter.updated_at === null ? 'not edited' : `edited ${formatDate(letter.updated_at)}`
}

// Cover letter of one analysis (.letter in the mock-up), below the skill columns
export function CoverLetterPanel({ analysisId }: { analysisId: string }) {
  const confirm = useConfirm()
  // Newest first, as the backend lists them; null while loading
  const [letters, setLetters] = useState<CoverLetter[] | null>(null)
  const [currentId, setCurrentId] = useState<string | null>(null)
  // Text in the field; differs from the current letter's content until Save
  const [draft, setDraft] = useState('')
  const [pending, setPending] = useState<PendingAction | null>(null)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  useEffect(() => {
    let ignore = false
    listCoverLetters(analysisId).then(
      (list) => {
        if (ignore) return
        setLetters(list)
        setCurrentId(list[0]?.id ?? null)
        setDraft(list[0]?.content ?? '')
      },
      (err: unknown) => {
        if (!ignore) setLoadError(getErrorMessage(err))
      },
    )
    return () => {
      ignore = true
    }
  }, [analysisId])

  const current = letters?.find((letter) => letter.id === currentId)
  const isDirty = current !== undefined && draft !== current.content
  const others = letters?.filter((letter) => letter.id !== currentId) ?? []

  function show(letter: CoverLetter | undefined) {
    setCurrentId(letter?.id ?? null)
    setDraft(letter?.content ?? '')
    setCopied(false)
  }

  // Unsaved edits live only in this component, so replacing the text in the field would lose them
  async function confirmDiscard(): Promise<boolean> {
    return (
      !isDirty ||
      confirm({
        title: 'Discard changes?',
        message: 'Discard your unsaved changes to this letter?',
        confirmLabel: 'Discard',
      })
    )
  }

  async function handleGenerate() {
    if (!(await confirmDiscard())) {
      return
    }
    setError(null)
    setPending('generate')
    try {
      const letter = await generateCoverLetter(analysisId)
      setLetters((previous) => [letter, ...(previous ?? [])])
      show(letter)
    } catch (err) {
      // 429 (rate limit), 502 (no answer from the model) and 503 (no API key) carry a readable detail.
      // No automatic retry: every attempt is a paid model call
      setError(getErrorMessage(err))
    } finally {
      setPending(null)
    }
  }

  async function handleSave() {
    if (current === undefined) {
      return
    }
    setError(null)
    setPending('save')
    try {
      // The response carries unsupported_skills checked again for the new text
      const saved = await updateCoverLetter(current.id, draft)
      setLetters((previous) => previous?.map((letter) => (letter.id === saved.id ? saved : letter)) ?? null)
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setPending(null)
    }
  }

  async function handleCopy() {
    setError(null)
    try {
      // Copies what the user sees, including unsaved edits. The Clipboard API exists only on
      // localhost or HTTPS; elsewhere navigator.clipboard is undefined and this throws
      await navigator.clipboard.writeText(draft)
      setCopied(true)
      setTimeout(() => setCopied(false), COPIED_MESSAGE_MS)
    } catch {
      setError(COPY_FAILED_MESSAGE)
    }
  }

  async function handleDelete() {
    if (current === undefined) {
      return
    }
    const confirmed = await confirm({
      title: 'Delete cover letter?',
      message: 'Delete this cover letter?',
      confirmLabel: 'Delete',
    })
    if (!confirmed) {
      return
    }
    setError(null)
    setPending('delete')
    try {
      await deleteCoverLetter(current.id)
      const rest = (letters ?? []).filter((letter) => letter.id !== current.id)
      setLetters(rest)
      // The next newest letter becomes the current one, or the panel goes back to "no letter"
      show(rest[0])
    } catch (err) {
      setError(getErrorMessage(err))
    } finally {
      setPending(null)
    }
  }

  async function handleShowOther(letter: CoverLetter) {
    if (await confirmDiscard()) {
      show(letter)
    }
  }

  function body() {
    if (letters === null) {
      return loadError ? (
        <ErrorBox>{loadError}</ErrorBox>
      ) : (
        <p className="mt-3 text-[14px] text-navy-muted">Loading…</p>
      )
    }
    if (pending === 'generate') {
      return (
        <>
          <p role="status" className="mt-3">
            {/* .spin in the mock-up; stops turning when the user asks for reduced motion */}
            <span className="mr-2 inline-block size-3.5 animate-spin rounded-full border-2 border-dash border-t-orange align-[-2px] motion-reduce:animate-none" />
            Generating… this can take a few seconds.
          </p>
          <div className="mt-3">
            <Button variant="primary" disabled>
              Generate cover letter
            </Button>
          </div>
        </>
      )
    }
    if (current === undefined) {
      return (
        <>
          <p className="mt-2 text-[14px] text-navy-muted">
            No cover letter yet. The letter uses only skills you have; missing skills are never mentioned.
          </p>
          <div className="mt-3">
            <Button variant="primary" onClick={handleGenerate}>
              Generate cover letter
            </Button>
          </div>
        </>
      )
    }
    return (
      <>
        {/* The warning does not block the letter: the user reviews it and decides */}
        {current.unsupported_skills.length > 0 ? (
          <div role="status" className="my-3 bg-navy px-3 py-2.5 text-[14px] font-bold text-white">
            Unsupported skills in the letter: {current.unsupported_skills.join(', ')}. Check before sending.
          </div>
        ) : (
          <div className="h-3" />
        )}
        <TextAreaField
          label="Cover letter"
          labelHidden
          rows={LETTER_ROWS}
          value={draft}
          onChange={(event) => setDraft(event.target.value)}
        />
        <p className="mt-1.5 text-[13px] text-navy-muted">Replace [Your name] before sending.</p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Button variant="primary" onClick={handleSave} disabled={!isDirty || pending !== null}>
            {pending === 'save' ? 'Saving…' : 'Save'}
          </Button>
          <Button onClick={handleCopy}>{copied ? 'Copied' : 'Copy'}</Button>
          <Button onClick={handleGenerate} disabled={pending !== null}>
            Generate again
          </Button>
          <Button variant="quiet" onClick={handleDelete} disabled={pending !== null}>
            Delete
          </Button>
        </div>
        {others.length > 0 && (
          <details className="mt-3 text-[14px]">
            <summary className="cursor-pointer">Other letters ({others.length})</summary>
            <ul>
              {others.map((letter) => (
                <li key={letter.id}>
                  {/* The list already holds every letter, so showing another one needs no request */}
                  <button
                    type="button"
                    onClick={() => handleShowOther(letter)}
                    className="mt-1 cursor-pointer text-[13px] text-navy-muted underline"
                  >
                    {formatDate(letter.created_at)} · {letter.updated_at === null ? 'not edited' : 'edited'}
                  </button>
                </li>
              ))}
            </ul>
          </details>
        )}
      </>
    )
  }

  return (
    <section className="mt-7 border-t-3 border-orange bg-paper px-3.5 pt-3 pb-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2.5">
        <h2 className="text-[18px] font-bold">Cover letter</h2>
        {current !== undefined && pending !== 'generate' && (
          <span className="text-[13px] text-navy-muted">
            Generated by {current.model} · {editedLabel(current)}
          </span>
        )}
      </div>
      {error && (
        <div className="mt-3">
          <ErrorBox>{error}</ErrorBox>
        </div>
      )}
      {body()}
    </section>
  )
}
