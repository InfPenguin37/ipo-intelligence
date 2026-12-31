import { type Issue, type Publication } from "./publication"
import { dayIST, instant } from "./time"

const day = 86_400_000_000n
const threshold = 45n * 60_000_000n
const midnight = (now: bigint) => instant(dayIST(now) + "T00:00:00+05:30")
export function calendar(doc: Publication, now: bigint) {
  const start = midnight(now)
  const boundary = start + 27_000_000_000n
  const cutoff = (now < boundary ? start - day : start) + 25_200_000_000n
  const f = doc.freshness
  return {
    overdue: !f.calendar_full_at || instant(f.calendar_full_at) < cutoff,
    partial: f.calendar_attempt_result === "partial",
    failed: f.calendar_attempt_result === "failed",
    today:dayIST(now), asOf:dayIST(instant(doc.as_of)),
  }
}
export function session(i: Issue, now: bigint) {
  const s = i.schedule?.sessions.find(s => dayIST(instant(s.closes_at)) === dayIST(now))
  if (!s?.opens_at) return "unknown"
  return instant(s.opens_at) <= now && now < instant(s.closes_at) ? "active" : "outside"
}
export function stale(i: Issue, observed: string | null, now: bigint) {
  return !!observed && session(i,now) === "active" && now - instant(observed) >= threshold
}
export function nextChange(doc: Publication, now: bigint) {
  const start = midnight(now)
  let next = start + day
  function consider(time: bigint) {
    if (time > now && time < next) next = time
  }
  consider(start + 27_000_000_000n)
  for (const i of doc.issues) {
    for (const s of i.schedule?.sessions ?? []) {
      if (s.opens_at) consider(instant(s.opens_at))
      consider(instant(s.closes_at))
    }
    for (const field of Object.values(i.subscriptions)) {
      if (field.observed_at) consider(instant(field.observed_at) + threshold)
    }
  }
  return Number((next - now + 999n) / 1000n)
}
