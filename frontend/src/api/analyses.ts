import { apiFetch, jsonBody } from './client'
import type { Analysis, AnalysisSummary } from './types'

export async function listAnalyses(): Promise<AnalysisSummary[]> {
  const response = await apiFetch('/analyses')
  return response.json()
}

export async function getAnalysis(id: string): Promise<Analysis> {
  const response = await apiFetch(`/analyses/${id}`)
  return response.json()
}

export async function createAnalysis(cvId: string, offerId: string): Promise<Analysis> {
  const response = await apiFetch('/analyses', jsonBody('POST', { cv_id: cvId, offer_id: offerId }))
  return response.json()
}

// The backend deletes the cover letters of the analysis together with it
export async function deleteAnalysis(id: string): Promise<void> {
  await apiFetch(`/analyses/${id}`, { method: 'DELETE' })
}
