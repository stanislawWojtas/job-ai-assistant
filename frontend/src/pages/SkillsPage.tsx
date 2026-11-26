import { useEffect, useState } from 'react'

import { getErrorMessage } from '../api/client'
import { getMySkills, listSkills, setMySkills } from '../api/skills'
import type { Skill } from '../api/types'
import { Button } from '../components/Button'
import { Chip } from '../components/Chip'
import { ErrorBox } from '../components/ErrorBox'
import { PageHeader } from '../components/PageHeader'
import { TextField } from '../components/TextField'

// Categories of backend/app/data/skills.json in the order of the page; any other one falls into "Other"
const CATEGORY_LABELS = new Map([
  ['language', 'Languages'],
  ['framework', 'Frameworks'],
  ['data_ml', 'Data & ML'],
  ['database', 'Databases'],
  ['cloud', 'Cloud'],
  ['devops', 'DevOps'],
  ['testing', 'Testing'],
  ['tool', 'Tools'],
  ['practice', 'Practices'],
])
const OTHER_CATEGORY_LABEL = 'Other'

function groupByCategory(skills: Skill[]): [string, Skill[]][] {
  const groups = new Map<string, Skill[]>([...CATEGORY_LABELS.values(), OTHER_CATEGORY_LABEL].map((label) => [label, []]))
  for (const skill of skills) {
    groups.get(CATEGORY_LABELS.get(skill.category ?? '') ?? OTHER_CATEGORY_LABEL)?.push(skill)
  }
  return [...groups].filter(([, items]) => items.length > 0)
}

function matchesQuery(skill: Skill, lowerQuery: string): boolean {
  return [skill.name, ...skill.aliases].some((term) => term.toLowerCase().includes(lowerQuery))
}

function sameIds(a: Set<number>, b: Set<number>): boolean {
  return a.size === b.size && [...a].every((id) => b.has(id))
}

export function SkillsPage() {
  // Sorted by name by the backend, so every list derived from it is sorted too
  const [dictionary, setDictionary] = useState<Skill[] | null>(null)
  // Profile as last saved on the server and as edited here; Save sends the edited one
  const [savedIds, setSavedIds] = useState<Set<number>>(new Set())
  const [selectedIds, setSelectedIds] = useState<Set<number>>(new Set())
  const [query, setQuery] = useState('')
  const [loadError, setLoadError] = useState<string | null>(null)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [saving, setSaving] = useState(false)
  const [justSaved, setJustSaved] = useState(false)

  useEffect(() => {
    Promise.all([listSkills(), getMySkills()]).then(
      ([allSkills, mySkills]) => {
        const ids = new Set(mySkills.map((skill) => skill.id))
        setDictionary(allSkills)
        setSavedIds(ids)
        setSelectedIds(ids)
      },
      (err: unknown) => setLoadError(getErrorMessage(err)),
    )
  }, [])

  function toggle(skillId: number) {
    const next = new Set(selectedIds)
    if (next.has(skillId)) {
      next.delete(skillId)
    } else {
      next.add(skillId)
    }
    setSelectedIds(next)
    setJustSaved(false)
  }

  async function handleSave() {
    setSaveError(null)
    setSaving(true)
    try {
      // PUT replaces the whole profile, so the full list is sent, not only the changes
      const saved = await setMySkills([...selectedIds])
      const ids = new Set(saved.map((skill) => skill.id))
      setSavedIds(ids)
      setSelectedIds(ids)
      setJustSaved(true)
    } catch (err) {
      setSaveError(getErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const isDirty = !sameIds(selectedIds, savedIds)
  const header = (
    <PageHeader
      title="Skill profile"
      description="Skills here count in every analysis, even if a CV does not mention them."
      actions={
        dictionary !== null && (
          <div className="flex items-center gap-3">
            {justSaved && (
              <span role="status" className="text-[14px] text-navy-muted">
                Saved
              </span>
            )}
            <Button variant="primary" onClick={handleSave} disabled={!isDirty || saving}>
              {saving ? 'Saving…' : 'Save'}
            </Button>
          </div>
        )
      }
    />
  )

  if (loadError) {
    return (
      <>
        {header}
        <ErrorBox>{loadError}</ErrorBox>
      </>
    )
  }
  if (dictionary === null) {
    return (
      <>
        {header}
        <p className="text-[14px] text-navy-muted">Loading…</p>
      </>
    )
  }

  const selected = dictionary.filter((skill) => selectedIds.has(skill.id))
  const lowerQuery = query.toLowerCase()
  const groups = groupByCategory(
    dictionary.filter((skill) => !selectedIds.has(skill.id) && matchesQuery(skill, lowerQuery)),
  )

  return (
    <>
      {header}
      {saveError && <ErrorBox>{saveError}</ErrorBox>}
      <div className="border-t-3 border-navy bg-paper px-3.5 py-3">
        <div className="mb-2 text-[13px] text-navy-muted">Your skills · {selected.length}</div>
        {selected.length === 0 && <p className="text-[14px]">No skills yet. Add them from the dictionary below.</p>}
        <div className="flex flex-wrap gap-2">
          {selected.map((skill) => (
            <Chip key={skill.id} variant="selected" aria-label={`Remove ${skill.name}`} onClick={() => toggle(skill.id)}>
              {skill.name} ×
            </Chip>
          ))}
        </div>
      </div>
      <TextField
        label="Search the dictionary"
        type="search"
        placeholder="e.g. Docker"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
      />
      {groups.length === 0 && <p className="my-[1em] text-[13px] text-navy-muted">No skill matches.</p>}
      {groups.map(([label, skills]) => (
        <div key={label} className="mt-4">
          <h2 className="mb-2 text-[13px] font-medium text-navy-muted">{label}</h2>
          <div className="flex flex-wrap gap-2">
            {skills.map((skill) => (
              <Chip key={skill.id} onClick={() => toggle(skill.id)}>
                + {skill.name}
              </Chip>
            ))}
          </div>
        </div>
      ))}
    </>
  )
}
