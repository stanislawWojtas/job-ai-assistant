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
