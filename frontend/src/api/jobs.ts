import { apiFetch, jsonBody } from './client'
import type { JobOffer, JobOfferCreate, JobOfferSummary, JobOfferUpdate } from './types'

export async function listJobs(): Promise<JobOfferSummary[]> {
  const response = await apiFetch('/jobs')
  return response.json()
}

export async function getJob(id: string): Promise<JobOffer> {
  const response = await apiFetch(`/jobs/${id}`)
  return response.json()
}

export async function createJob(data: JobOfferCreate): Promise<JobOffer> {
  const response = await apiFetch('/jobs', jsonBody('POST', data))
  return response.json()
}

export async function updateJob(id: string, changes: JobOfferUpdate): Promise<JobOffer> {
  const response = await apiFetch(`/jobs/${id}`, jsonBody('PATCH', changes))
  return response.json()
}

export async function deleteJob(id: string): Promise<void> {
  await apiFetch(`/jobs/${id}`, { method: 'DELETE' })
}
