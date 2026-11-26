import { apiFetch, jsonBody } from './client'
import type { AnalysisSummary } from './types'

export async function listAnalyses(): Promise<AnalysisSummary[]> {
  const response = await apiFetch('/analyses')
  return response.json()
}

// The response also holds the skill lists; this stage only needs the id of the new analysis
export async function createAnalysis(cvId: string, offerId: string): Promise<AnalysisSummary> {
  const response = await apiFetch('/analyses', jsonBody('POST', { cv_id: cvId, offer_id: offerId }))
  return response.json()
}
