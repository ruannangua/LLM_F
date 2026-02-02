// src/api.ts
export type Character = {
  id: number
  name: string
  bio: string
  system_prompt?: string
}

export type ChatMessage = {
  id: number
  role: "user" | "assistant"
  text: string
  created_at: string
}

export async function apiGet<T>(url: string): Promise<T> {
  const res = await fetch(url, { method: "GET" })
  if (!res.ok) throw new Error(`GET ${url} failed: ${res.status}`)
  return res.json()
}

export async function apiPost<T>(url: string, body: any): Promise<T> {
  const res = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  })
  if (!res.ok) {
    const text = await res.text().catch(() => "")
    throw new Error(`POST ${url} failed: ${res.status}, ${text}`)
  }
  return res.json()
}

export function getSessionKey(characterId: number) {
  return `session:${characterId}`
}

export function loadSessionId(characterId: number) {
  return localStorage.getItem(getSessionKey(characterId))
}

export function saveSessionId(characterId: number, sessionId: string) {
  localStorage.setItem(getSessionKey(characterId), sessionId)
}
