import { z } from "zod"
import { instant } from "./time"

const obj = z.strictObject
const amount = z.number().finite()
const date = z.iso.date().refine(s => !s.startsWith("0000"))
// Phase 4 accepts minute precision too. Keep the original offset and text for
// receipts, and retain the publisher's microsecond limit for fractional seconds.
const time = z.union([
  z.iso.datetime({offset:true, precision:-1}),
  z.iso.datetime({offset:true}).refine(s => !/\.\d{7}/.test(s)),
]).refine(s => !s.startsWith("0000") && Number.isFinite(Date.parse(s)))
const hash = z.string().regex(/^[a-f0-9]{64}$/)
const label = z.enum(["Fictional calendar", "Fictional exchange", "Fictional issuer"])
const exchange = z.enum(["NSE", "BSE"])
const withheld = obj({availability: z.literal("withheld"), reason: z.literal("ml_deferred"), values: z.null()})
export const id = z.string().regex(/^(?:fictional|chittorgarh):[0-9]+$/)

const recorded = {availability: z.literal("available"), value: amount, observed_at: time, source: label, carried: z.boolean()}
const absent = {availability: z.enum(["missing", "rights_withheld"]), value: z.null(),
  observed_at: z.null(), source: z.null(), carried: z.literal(false)}
const multiple = z.literal("multiple")
const demand = z.union([obj({...recorded, unit: multiple}), obj({...absent, unit: multiple})])
const financial = z.union([
  obj({...recorded, unit: z.literal("INR crore").nullable(),
    period: z.string().regex(/^(?:FY)?\s*\d{2,4}(?:[- /]\d{2,4})?$/).nullable(),
    basis: z.enum(["standalone", "consolidated"]).nullable()}),
  obj({...absent, unit: z.null(), period: z.null(), basis: z.null()}),
])
const event = obj({...recorded, unit: multiple, published_at: time, ingested_at: time})
const milestone = obj({
  event_at: time,
  roles: z.array(z.enum(["opening", "daily_close", "final"])).min(1),
  fields: obj({sub_overall: event, sub_retail: event, sub_qib: event, sub_nii: event})
    .partial().refine(fields => Object.keys(fields).length > 0),
})
const price = obj({...recorded, unit: z.literal("INR/share")})
const outcome = obj({
  status: z.enum(["verified", "invalid_latest_outcome", "outcome_pending"]),
  reason: z.enum(["undefined_percentage", "missing_listing_date", "not_due", "unconfirmed_venue",
    "missing_nse_open", "missing_bse_open", "missing_final_issue_price", "outcome_pending",
    "invalid_latest_outcome", "rights_withheld"]).nullable(),
  listing_date: date.nullable(), listing_open_exchange: exchange.nullable(),
  final_issue_price: amount.nullable(), listing_open_price: amount.nullable(),
  listing_open_gain_pct: amount.nullable(), listing_open_gain_rupees: amount.nullable(),
  verified_at: time.nullable(), revision: hash.nullable(),
  field_receipts: obj({listing_open_price: price.optional(), final_issue_price: price.optional()}),
}).refine(o => {
  for (const key of ["listing_open_price", "final_issue_price"] as const) {
    if (o[key] !== (o.field_receipts[key]?.value ?? null)) return false
  }
  if (o.status === "verified") {
    return o.verified_at && o.revision && o.listing_date && o.listing_open_exchange &&
      o.final_issue_price !== null && o.listing_open_price !== null && o.listing_open_gain_rupees !== null &&
      (o.final_issue_price === 0 ? o.listing_open_gain_pct === null && o.reason === "undefined_percentage"
        : o.listing_open_gain_pct !== null && o.reason === null)
  }
  return o.reason && !o.verified_at && !o.revision && o.listing_open_gain_rupees === null && o.listing_open_gain_pct === null
})

const receipt = obj({source: label, observed_at: time, ingested_at: time.nullable(), carried: z.boolean()})
const receipts = obj({name: receipt, opening_date: receipt.optional(), closing_date: receipt.optional(),
  listing_date: receipt.optional(), exchanges: receipt.optional(), source_status: receipt.optional(),
  issue_size_cr: receipt.optional(), price_band_low: receipt.optional(), price_band_high: receipt.optional()})
const common = {
  issue_id: id, name: z.string().min(1).refine(s => [...s].length <= 160 && !/[\x00-\x1f<>/\\?]/.test(s)),
  status: z.enum(["withdrawn", "postponed", "suspended", "listed", "upcoming", "closed",
    "awaiting dates", "closing today", "open"]), visible: z.boolean(),
  opening_date: date.nullable(), closing_date: date.nullable(), listing_date: date.nullable(),
  exchanges: z.array(exchange), price_band_low: amount.nullable(), price_band_high: amount.nullable(),
  issue_size_cr: amount.nullable(), calendar_source: label,
  subscriptions: obj({sub_overall: demand, sub_retail: demand, sub_qib: demand, sub_nii: demand}),
  financials: obj({latest_total_income_cr: financial, latest_annual_pat_cr: financial, latest_net_worth_cr: financial}),
  milestones: z.array(milestone), outcome,
  schedule: obj({source: label, observed_at: time,
    sessions: z.array(obj({opens_at: time.nullable(), closes_at: time})).min(1)}).nullable(),
  data_quality: z.array(z.literal("financial_statement_incomplete")).max(1),
}
const issueV2 = obj({...common, calendar_receipts: receipts}).refine(i =>
  (["opening_date", "closing_date", "listing_date", "price_band_low", "price_band_high", "issue_size_cr"] as const)
    .every(k => (i[k] !== null) === Boolean(i.calendar_receipts[k])))
const count = z.int().nonnegative()
const envelope = {
  currency: z.literal("INR"), timezone: z.literal("Asia/Kolkata"), kind: z.literal("synthetic"),
  revision_id: hash, as_of: time, published_at: time, next_refresh_at: time.nullish(),
  attribution: z.array(label), forecasts: withheld, accuracy: withheld,
  freshness: obj({calendar_attempt_result: z.enum(["complete", "partial", "failed"]).nullable(),
    calendar_full_at: time.nullable(), calendar_attempt_at: time.nullable()})
    .refine(f => (f.calendar_attempt_at === null) === (f.calendar_attempt_result === null)),
  results: obj({verified: count, pending: count, positive: count, negative: count, flat: count,
    percentage_count: count, mean_pct: amount.nullable(), median_pct: amount.nullable(),
    start_date: date.nullable(), end_date: date.nullable()}).refine(r =>
      (r.percentage_count === 0) === (r.mean_pct === null) && (r.mean_pct === null) === (r.median_pct === null)
      && (r.verified === 0) === (r.start_date === null) && (r.start_date === null) === (r.end_date === null)),
}
const schema = z.discriminatedUnion("schema_version", [
  obj({...envelope, schema_version: z.literal(1), issues: z.array(obj(common))}),
  obj({...envelope, schema_version: z.literal(2), activated_at: time, issues: z.array(issueV2)}),
])

export type Publication = z.infer<typeof schema>
export type Issue = Publication["issues"][number]
export type Snapshot = ReturnType<typeof parse>

function freeze<T>(value: T): T {
  if (value && typeof value === "object") {
    Object.values(value).forEach(freeze)
    Object.freeze(value)
  }
  return value
}

// Python checks raw duplicate keys, digest, venue, chronology and business arithmetic.
export function parse(raw: unknown, now: bigint) {
  const doc = freeze(schema.parse(raw))
  const activation = doc.schema_version === 2 ? instant(doc.activated_at) : null
  if ((activation ?? instant(doc.published_at)) > now) throw Error("Future publication")
  const byId = new Map<string, Issue>()
  for (const issue of doc.issues) {
    if (byId.has(issue.issue_id)) throw Error("Duplicate ID")
    byId.set(issue.issue_id, issue)
  }
  return Object.freeze({doc, activation, lookup: (key: string) => byId.get(key)})
}
