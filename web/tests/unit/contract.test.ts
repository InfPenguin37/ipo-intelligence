import { createHash } from "node:crypto"
import { readFileSync } from "node:fs"
import { it, expect } from "vitest"
import { verify } from "../../src/bytes"
import { parse } from "../../src/publication"
import { instant } from "../../src/time"

const file = (v = 2) => readFileSync("../tests/fixtures/hosting/publication-v" + v + ".json")
const now = () => instant("2026-04-10T10:00:00+05:30")
const url = "http://127.0.0.1/current.json"
function reply(bytes = file(), status = 200, mime = "application/json", address = url, tag?: string) {
  const response = new Response(status === 304 ? null : new Uint8Array(bytes), {status,
    headers: {"Content-Type": mime, ETag: tag ?? '"' + createHash("sha256").update(bytes).digest("hex") + '"'}})
  return Object.defineProperty(response, "url", {value: address})
}

it.each([1,2])("reads the untouched v%i file and only accepts a known 304", async v => {
  const snap = await verify(reply(file(v)), url, now)
  expect(snap.activation).toBe(v === 1 ? null : now())
  const row = snap.lookup("fictional:1")!
  expect("calendar_receipts" in row).toBe(v === 2)
  expect(Object.isFrozen(row.outcome)).toBe(true)
  expect(await verify(reply(file(v), 304), url, now, snap)).toBe(snap)
  await expect(verify(reply(file(v), 304), url, now)).rejects.toThrow()
  await expect(verify(reply(file(3 - v), 304), url, now, snap)).rejects.toThrow()
})
it("rejects invalid envelopes, deep fields, missing receipts and inconsistent absence", () => {
  const value = JSON.parse(file().toString())
  const row = value.issues[0]
  const check = (patch: object) => expect(() => parse({...value, ...patch}, now())).toThrow()
  const issue = (patch: object) => check({issues: [{...row, ...patch}]})
  for (const patch of [{kind: "live"}, {schema_version: 3}, {issues: [row, row]}, {currency: "USD"},
    {next_refresh_at: "2026-04-11T11:00:00"}, {attribution:["private"]}, {timezone:"UTC"},
    {forecasts: {...value.forecasts, values: []}}, {accuracy:null}, {as_of:"2026-02-29T00:00:00Z"},
    {activated_at:"2026-04-10T04:30:00.000001Z"}, {results: {...value.results, mean_pct:null}}]) check(patch)
  for (const patch of [{status:"unknown"}, {issue_id:"../"}, {issue_size_cr:Infinity}, {name:"<x>"},
    {closing_date:null}, {calendar_receipts:{...row.calendar_receipts, name:{...row.calendar_receipts.name, raw:"private"}}},
    {outcome:{...row.outcome, field_receipts:{}}}, {opening_date:"2026-02-29"}]) issue(patch)
  for (const patch of [{unit:"%"}, {availability:"missing"}, {source:"private"}, {value:null}, {debug:"secret"}]) {
    issue({subscriptions:{...row.subscriptions, sub_retail:{...row.subscriptions.sub_retail, ...patch}}})
  }
  expect(parse({...value, next_refresh_at:null}, now()).doc.next_refresh_at).toBeNull()
})
it("fails closed on mismatched identity, MIME, origin, HTTP, empty, malformed and invalid UTF-8", async () => {
  for (const response of [reply(Buffer.from([])), reply(Buffer.from("{")), reply(Buffer.from([255])),
    reply(file(), 503), reply(file(), 200, "text/plain"), reply(file(), 200, undefined, url + "/other"),
    reply(file(), 200, undefined, url, '"' + "0".repeat(64) + '"')]) {
    await expect(verify(response, url, now)).rejects.toThrow()
  }
})

it.each([1, 2])("v%i accepts offset-aware minutes at every level without losing precision", v => {
  const doc = JSON.parse(file(v).toString())
  doc.published_at = "2026-04-10T10:00+05:30"
  if (v === 2) doc.activated_at = "2026-04-10T04:30Z"
  doc.issues[0].outcome.verified_at = "2026-04-10T00:30-04:00"
  const next = "2026-04-10T11:30+05:30"
  const parsed = parse({...doc, next_refresh_at:next}, now())
  expect(parsed.doc.next_refresh_at).toBe(next)
  expect(instant(parsed.doc.published_at)).toBe(now())
  expect(instant(parsed.doc.issues[0]!.outcome.verified_at!)).toBe(now())
  expect(instant(next)).toBe(instant("2026-04-10T06:00:00.000000Z"))
  expect(instant("2026-04-10T06:00:00.000001Z")).toBe(instant(next) + 1n)
  for (const bad of ["2026-04-10T11:30", "2026-02-29T11:30Z", "2026-04-10T11:60Z",
    "2026-04-10T11:30+25:00", "2026-04-10T11:30:00.1234567Z"]) {
    expect(() => parse({...doc, next_refresh_at:bad}, now())).toThrow()
  }
})
