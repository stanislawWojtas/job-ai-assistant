import type { ExtractedSkill } from '../api/types'
import { offerWeightLabel, sectionLabel } from '../format'
import { Chip } from './Chip'

const IMPLIED_LABEL = 'implied'

type SkillChipsProps = {
  kind: 'cv' | 'offer'
  hint: string
  emptyText: string
  skills: ExtractedSkill[]
  openSkill: string | null
  onToggle: (skill: string) => void
}

// "Detected skills" card: one chip per skill found by the backend NLP module; an open chip shows its evidence
export function SkillChips({ kind, hint, emptyText, skills, openSkill, onToggle }: SkillChipsProps) {
  const open = skills.find((skill) => skill.skill === openSkill)
  const sectionPrefix = kind === 'cv' ? 'CV section' : 'Offer section'

  return (
    <div className="mb-3.5 border-t-3 border-navy bg-paper px-3.5 py-3">
      <div className="mb-2 text-[13px] text-navy-muted">{hint}</div>
      {skills.length === 0 && <p className="text-[14px]">{emptyText}</p>}
      <div className="flex flex-wrap gap-2">
        {skills.map((skill) => {
          const isOpen = skill.skill === openSkill
          // Offers show the requirement weight; CVs mark only skills inferred through "implies"
          const label = kind === 'offer' ? offerWeightLabel(skill.weight) : skill.inferred ? IMPLIED_LABEL : null
          return (
            <Chip
              key={skill.skill}
              variant={isOpen ? 'open' : 'default'}
              aria-pressed={isOpen}
              onClick={() => onToggle(skill.skill)}
            >
              {skill.skill}
              {label && (
                <span
                  className={`font-mono text-[12px] font-medium whitespace-nowrap ${isOpen ? 'text-orange-light' : 'text-orange'}`}
                >
                  {label}
                </span>
              )}
            </Chip>
          )
        })}
      </div>
      {open && (
        <div className="mt-3 border-l-3 border-orange bg-paper px-3 py-2 text-[14px]">
          <b>{open.skill}</b>
          {open.inferred && <span className="text-[13px] text-navy-muted"> · implied by another skill in the CV</span>}
          {open.evidence.map((evidence, index) => (
            <p key={index} className="mt-1">
              <span className="text-[13px] text-navy-muted">
                {sectionPrefix}: {sectionLabel(evidence.section)}
              </span>
              <br />“{evidence.snippet}”
            </p>
          ))}
        </div>
      )}
    </div>
  )
}
