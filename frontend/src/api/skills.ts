import { apiFetch, jsonBody } from './client'
import type { Skill } from './types'

export async function listSkills(): Promise<Skill[]> {
  const response = await apiFetch('/skills')
  return response.json()
}

export async function getMySkills(): Promise<Skill[]> {
  const response = await apiFetch('/me/skills')
  return response.json()
}

// Replaces the whole profile and returns its new state
export async function setMySkills(skillIds: number[]): Promise<Skill[]> {
  const response = await apiFetch('/me/skills', jsonBody('PUT', { skill_ids: skillIds }))
  return response.json()
}
