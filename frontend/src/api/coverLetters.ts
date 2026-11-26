import { apiFetch, jsonBody } from './client'
import type { CoverLetter } from './types'

// Newest first
export async function listCoverLetters(analysisId: string): Promise<CoverLetter[]> {
  const response = await apiFetch(`/cover-letters?match_analysis_id=${analysisId}`)
  return response.json()
}

// Calls the language model on the backend: a paid request, sent only on a click
export async function generateCoverLetter(analysisId: string): Promise<CoverLetter> {
  const response = await apiFetch('/cover-letters', jsonBody('POST', { match_analysis_id: analysisId }))
  return response.json()
}

// No model call: the backend only checks the new text for unsupported skills again
export async function updateCoverLetter(id: string, content: string): Promise<CoverLetter> {
  const response = await apiFetch(`/cover-letters/${id}`, jsonBody('PATCH', { content }))
  return response.json()
}

export async function deleteCoverLetter(id: string): Promise<void> {
  await apiFetch(`/cover-letters/${id}`, { method: 'DELETE' })
}
