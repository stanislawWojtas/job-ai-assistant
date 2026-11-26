import type { ReactNode } from 'react'

// Presentation only: the sections that set skill weights are found by the backend
const MAX_HEADING_LENGTH = 40
// Headings written in normal case; compared without letter case and a trailing ":"
const KNOWN_HEADINGS = [
  'about the role',
  'about us',
  'about the job',
  'requirements',
  'responsibilities',
  'nice to have',
  'benefits',
  'we offer',
]

// Same as BULLET_CHARS, MAX_SNIPPET_LENGTH and NON_BREAKING_HYPHEN in backend/app/core/constants.py
const LEADING_BULLETS = /^[-*•–·]+/
const MAX_SNIPPET_LENGTH = 200
const NON_BREAKING_HYPHEN = '‑'

type LineKind = 'gap' | 'name' | 'heading' | 'text'

// .nm1, .hd and .ln from docs/design/screens-mock.html
const LINE_CLASSES: Record<Exclude<LineKind, 'gap'>, string> = {
  name: 'text-[26px] font-bold tracking-[0.02em]',
  heading: 'my-1.5 border-b border-navy pb-0.5 text-[13px] font-bold tracking-[0.06em] uppercase',
  text: '-mx-1.5 px-1.5 py-px',
}
// The mock-up's .ln.mk colour, used only here, so it is not a palette token
const MARKED_CLASSES = 'bg-[#ffe2cc] shadow-[inset_3px_0_var(--color-orange)]'

function lineKind(line: string, index: number, isCv: boolean): LineKind {
  const text = line.trim()
  if (!text) {
    return 'gap'
  }
  // "Has a cased letter and no lowercase one" also works for letters outside A-Z
  const isUpperCase = text === text.toUpperCase() && text !== text.toLowerCase()
  if (isCv && index === 0 && isUpperCase) {
    return 'name'
  }
  const isKnownHeading = KNOWN_HEADINGS.includes(text.toLowerCase().replace(/:$/, ''))
  if (text.length < MAX_HEADING_LENGTH && (isUpperCase || isKnownHeading)) {
    return 'heading'
  }
  return 'text'
}

// The same steps skill_extractor.py uses to turn a line into an evidence snippet, so the
// comparison can be exact: a substring test would also mark other lines containing a short snippet
function toSnippet(line: string): string {
  return line.replaceAll(NON_BREAKING_HYPHEN, '-').trim().replace(LEADING_BULLETS, '').trim().slice(0, MAX_SNIPPET_LENGTH)
}

type PaperSheetProps = {
  text: string
  isCv: boolean
  // Evidence snippets whose lines are highlighted
  snippets: string[]
  // Printed above the text, e.g. the title and company of a job offer
  children?: ReactNode
}

// The CV or job offer text rendered as a sheet of paper (.paper in the mock-up)
export function PaperSheet({ text, isCv, snippets, children }: PaperSheetProps) {
  return (
    <div className="max-w-[760px] border border-dash bg-paper px-[clamp(18px,5vw,56px)] py-[clamp(20px,4vw,48px)] text-[15px] wrap-break-word shadow-[6px_6px_0_var(--color-grid)]">
      {children}
      {text.split(/\r?\n/).map((line, index) => {
        const kind = lineKind(line, index, isCv)
        if (kind === 'gap') {
          return <div key={index} className="h-3" />
        }
        const isMarked = snippets.includes(toSnippet(line))
        return (
          <div key={index} className={`${LINE_CLASSES[kind]} ${isMarked ? MARKED_CLASSES : ''}`}>
            {line}
          </div>
        )
      })}
    </div>
  )
}
