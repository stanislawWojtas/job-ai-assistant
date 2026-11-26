import { apiFetch, jsonBody } from './client'
import type { Cv, CvCreate, CvSummary, CvUpdate } from './types'

export async function listCvs(): Promise<CvSummary[]> {
  const response = await apiFetch('/cvs')
  return response.json()
}

export async function getCv(id: string): Promise<Cv> {
  const response = await apiFetch(`/cvs/${id}`)
  return response.json()
}

export async function createCv(data: CvCreate): Promise<Cv> {
  const response = await apiFetch('/cvs', jsonBody('POST', data))
  return response.json()
}

export async function uploadCv(name: string, file: File): Promise<Cv> {
  const form = new FormData()
  form.append('name', name)
  form.append('file', file)
  // No Content-Type header: the browser sets multipart/form-data together with its boundary
  const response = await apiFetch('/cvs/upload', { method: 'POST', body: form })
  return response.json()
}

export async function updateCv(id: string, changes: CvUpdate): Promise<Cv> {
  const response = await apiFetch(`/cvs/${id}`, jsonBody('PATCH', changes))
  return response.json()
}

export async function deleteCv(id: string): Promise<void> {
  await apiFetch(`/cvs/${id}`, { method: 'DELETE' })
}
