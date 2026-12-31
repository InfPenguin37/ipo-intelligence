import { type Snapshot, parse } from "./publication"

export type Accepted = Snapshot & { readonly tag: string }

export async function verify(response: Response, url: string, now: () => bigint, active?: Accepted): Promise<Accepted> {
  const tag = response.headers.get("ETag")
  if (response.url !== url || response.redirected || !tag || !/^"[a-f0-9]{64}"$/.test(tag)) {
    throw Error("Untrusted response")
  }
  if (response.status === 304 && active?.tag === tag) return active
  if (response.status !== 200 || !/^application\/json(?:;\s*charset=utf-8)?$/i.test(response.headers.get("Content-Type") ?? "")) {
    throw Error("Unavailable publication")
  }
  const bytes = await response.arrayBuffer()
  const hash = await crypto.subtle.digest("SHA-256", bytes)
  const hex = Array.from(new Uint8Array(hash), b => b.toString(16).padStart(2, "0")).join("")
  if ('"' + hex + '"' !== tag) throw Error("Unexpected response bytes")
  const raw: unknown = JSON.parse(new TextDecoder("utf-8", {fatal: true}).decode(bytes))
  return Object.freeze({...parse(raw, now()), tag})
}
