import { createHash } from "node:crypto"
import { afterEach, expect, it, vi } from "vitest"
import { scenario, reference } from "../scenarios"
import { calendar, nextChange, session, stale } from "../../src/freshness"
import { dayIST, instant } from "../../src/time"
import { reader } from "../../src/reader"

const now = instant(reference)
const url = "http://127.0.0.1/current.json"
const {doc} = scenario().snapshot
function reply(data: unknown = doc) {
  const body = JSON.stringify(data)
  const tag = '"' + createHash("sha256").update(body).digest("hex") + '"'
  return Object.defineProperty(new Response(body,{headers:{"Content-Type":"application/json",ETag:tag}}),"url",{value:url})
}
afterEach(()=>{vi.useRealTimers()})

it.each(["10:00:00", "10:44:59.999999", "10:45:00", "16:59:59.999999", "17:00:00",
  "07:29:59.999999", "07:30:00"])("agrees with publication_io.inspect at %s IST", time => {
  const morning = time.startsWith("07")
  const at = (morning ? "2026-04-11T" : "2026-04-10T") + time + "+05:30"
  // Exercise session boundaries on the next day using a published multi-day session.
  const valid = at.replace("04-10", "04-11")
  const {snapshot, inspector} = scenario("busy", valid)
  const t = instant(valid)
  expect(calendar(snapshot.doc, t).overdue).toBe(inspector.calendar_overdue)
  const fields = Object.fromEntries(snapshot.doc.issues.filter(i => session(i,t)==="active")
    .map(i => [i.issue_id,Object.entries(i.subscriptions).filter(([,v])=>stale(i,v.observed_at,t)).map(([k])=>k).sort()]))
  expect(fields).toEqual(inspector.stale_subscription_fields)
})
it("respects exact ages, unknown sessions and New Year rollover", () => {
  const i = doc.issues.find(i=>i.issue_id==="fictional:6")!
  const t = instant("2026-04-10T10:45:00+05:30")
  expect(stale(i,i.subscriptions.sub_retail.observed_at,t-1n)).toBe(false)
  expect(stale(i,i.subscriptions.sub_retail.observed_at,t)).toBe(true)
  expect(nextChange(doc,t-1n)).toBe(1)
  expect(session(doc.issues.find(i=>i.issue_id==="fictional:5")!,now)).toBe("unknown")
  const year = instant("2026-12-31T18:30:00Z")
  expect(dayIST(year-1n)).toBe("2026-12-31")
  expect(dayIST(year)).toBe("2027-01-01")
  expect(nextChange(doc,year-1n)).toBe(1)
  expect(calendar(scenario("partial").snapshot.doc, now)).toMatchObject({overdue:true,partial:true})
})
it("coalesces, bounds timeout and ignores late success or error", async () => {
  vi.useFakeTimers()
  const slow = Promise.withResolvers<Response>()
  const later = Promise.withResolvers<Response>()
  const transport = vi.fn<typeof fetch>().mockReturnValueOnce(slow.promise).mockResolvedValueOnce(reply())
    .mockReturnValueOnce(later.promise).mockResolvedValueOnce(reply())
  const r = reader(url,transport,()=>now)
  const old = r.check()
  await r.check()
  expect(transport).toHaveBeenCalledTimes(1)
  await vi.advanceTimersByTimeAsync(10000)
  expect(r.current().phase).toBe("unavailable")
  await r.check()
  slow.resolve(new Response(null,{status:503}))
  await old
  expect(r.current().phase).toBe("ready")
  const obsolete = r.check()
  r.conceal()
  expect(r.current().data).toBeUndefined()
  await r.check()
  later.reject(Error())
  await obsolete
  expect(r.current().phase).toBe("ready")
})
it("keeps data only on transport failure and applies activation order even after removal", async () => {
  const transport = vi.fn<typeof fetch>()
  const r = reader(url,transport,()=>now)
  transport.mockResolvedValueOnce(reply()).mockRejectedValueOnce(Error())
    .mockResolvedValueOnce(reply({...doc, as_of:"2026-04-10T10:54:00+05:30",activated_at:reference}))
    .mockResolvedValueOnce(reply()).mockResolvedValueOnce(reply({...doc,activated_at:reference}))
    .mockResolvedValueOnce(new Response(null,{status:503}))
  await r.check()
  const original = r.current().data
  await r.check()
  expect(r.current()).toEqual({phase:"offline",data:original})
  await r.check()
  expect(r.current().data?.activation).toBe(now)
  await r.check()
  expect(r.current().data).toBeUndefined()
  await r.check()
  expect(r.current().phase).toBe("ready")
  await r.check()
  expect(r.current().data).toBeUndefined()
})
