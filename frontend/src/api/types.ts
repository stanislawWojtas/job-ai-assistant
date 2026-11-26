// Mirrors the schemas in backend/app/schemas: ids are UUID strings, dates are ISO strings

export type SkillEvidence = {
  section: string
  snippet: string
}

export type ExtractedSkill = {
  skill: string
  // CV: strength of the evidence. Offer: requirement weight (w_req) from the offer section
  weight: number
  inferred: boolean
  evidence: SkillEvidence[]
}

export type CvSummary = {
  id: string
  name: string
  created_at: string
}

export type Cv = CvSummary & {
  user_id: string
  content: string
  extracted_skills: ExtractedSkill[] | null
}

export type CvCreate = {
  name: string
  content: string
}

export type CvUpdate = Partial<CvCreate>

export type JobOfferSummary = {
  id: string
  title: string
  company: string | null
  created_at: string
}

export type JobOffer = JobOfferSummary & {
  user_id: string
  description: string
  extracted_skills: ExtractedSkill[] | null
}

export type JobOfferCreate = {
  title: string
  company: string | null
  description: string
}

export type JobOfferUpdate = Partial<JobOfferCreate>

export type Skill = {
  id: number
  name: string
  aliases: string[]
  implies: string[]
  category: string | null
}

export type AnalysisSummary = {
  id: string
  cv_id: string
  offer_id: string
  score_semantic: number
  score_skill: number
  score_final: number
  method_version: string
  created_at: string
}

export type MissingSkill = {
  skill: string
  // Requirement weight from the offer section
  w_req: number
  offer_evidence: SkillEvidence[]
}

export type MatchedSkill = MissingSkill & {
  match_strength: number
  // implied and profile are hints: the candidate has the skill, but this CV does not state it
  source: 'cv' | 'implied' | 'profile'
  // Implied skills carry the lines of the CV skill they follow from; empty for profile skills
  cv_evidence: SkillEvidence[]
}

export type Analysis = AnalysisSummary & {
  user_id: string
  matched_skills: MatchedSkill[]
  missing_skills: MissingSkill[]
}

export type CoverLetter = {
  id: string
  match_analysis_id: string
  user_id: string
  content: string
  // Skills of the letter outside the analysis, checked by the backend skill extractor
  unsupported_skills: string[]
  model: string
  prompt_version: string
  input_tokens: number
  output_tokens: number
  created_at: string
  // null until the user edits the letter
  updated_at: string | null
}
