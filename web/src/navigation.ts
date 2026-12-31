import { z } from "zod"
import { id, type Issue, type Publication } from "./publication"
import { dayIST, instant } from "./time"

export const groups = {
  dated: "Announced openings", awaiting: "Awaiting dates", closed: "Bidding closed",
  paused: "Postponed or suspended", withdrawn: "Withdrawn",
}
export type Group = keyof typeof groups
export const outcomes = {verified:"Verified", gain:"Gain", loss:"Loss", flat:"Flat", pending:"Pending"}
const offerSorts = {name:"Company", opens:"Opens", closes:"Closes", size:"Issue size"}
export const sorts = {
  open: {priority:"Closing today first", ...offerSorts, overall:"Overall", retail:"Retail", qib:"QIB", nii:"NII"},
  upcoming: offerSorts,
  results: {date:"Listing date", name:"Company", issue:"Final issue price", opening:"Opening price",
    gain:"Gain ₹", pct:"Gain %"},
}
export type List = keyof typeof sorts
type Page = List | "home" | "ipo" | "methodology" | "missing"
type Params = Partial<Record<"q"|"sort"|"dir"|"page"|"outcome"|"from"|"to"|"minCr"|"maxCr"|"closing"|"group"|"topic", string>>
export type Route = {page: Page, key?: string, params: Params, error?: string}
export const issueLink = (key: string) => "#/ipo/" + encodeURIComponent(key)
export const normal = (s: string) => s.trim().replace(/\s+/g, " ")
export function matches(i: Issue, q = "") {
  const term = normal(q).toLowerCase()
  return normal(i.name).toLowerCase().includes(term) || i.issue_id === term
}
export function isList(page: Page): page is List {
  return Object.hasOwn(sorts, page)
}
export const defaultSort = {open:"priority", upcoming:"opens", results:"date"}
export const defaultDir = (key: string) => key === "date" ? "desc" : "asc"

function parameters(page: Page, raw: string) {
  const query = new URLSearchParams(raw)
  const get = (key: string) => query.getAll(key).length === 1 ? query.get(key)! : ""
  const p: Params = {}
  let error: string | undefined
  if (page === "methodology" && ["benchmark","freshness","coverage","forecasts"].includes(get("topic"))) {
    p.topic = get("topic")
  }
  if (isList(page)) {
    const q = Array.from(normal(get("q"))).slice(0, 100).join("")
    if (q) p.q = q
    const key = get("sort")
    if (Object.hasOwn(sorts[page], key) && key !== defaultSort[page]) p.sort = key
    const dir = get("dir")
    if (["asc","desc"].includes(dir) && dir !== defaultDir(p.sort ?? defaultSort[page])) p.dir = dir
    if (/^[1-9]\d{0,8}$/.test(get("page")) && get("page") !== "1") p.page = get("page")
    if (page === "results") {
      if (Object.hasOwn(outcomes, get("outcome"))) p.outcome = get("outcome")
      const from = get("from"), to = get("to")
      if ([from,to].some(s => s && (!z.iso.date().safeParse(s).success || s.startsWith("0000"))) ||
          (from && to && from > to)) error = "Use a valid date range, earliest date first."
      else {
        if (from) p.from = from
        if (to) p.to = to
      }
    } else {
      if (page === "open" && get("closing") === "today") p.closing = "today"
      if (page === "upcoming" && Object.hasOwn(groups, get("group"))) p.group = get("group")
      const min = get("minCr"), max = get("maxCr")
      if ([min,max].some(s => s && (!/^-?(?:\d+\.?\d*|\.\d+)$/.test(s) || !Number.isFinite(+s))) ||
          (min && max && +min > +max)) error = "Use a valid size range, smallest amount first."
      else {
        if (min) p.minCr = min
        if (max) p.maxCr = max
      }
    }
  }
  return {params:p, error}
}

export function route(hash: string): Route {
  const missing: Route = {page:"missing", params:{}}
  if (!hash) hash = "#/"
  try { decodeURIComponent(hash) } catch { return missing }
  const [path, raw = ""] = hash.slice(2).split(/\?(.*)/s)
  if (!hash.startsWith("#/") || path === undefined) return missing
  if (path.startsWith("ipo/")) {
    const key = decodeURIComponent(path.slice(4))
    return id.safeParse(key).success ? {page:"ipo", key, params:{}} : missing
  }
  if (path === "" || path === "open" || path === "upcoming" || path === "results" || path === "methodology") {
    const page = path || "home"
    return {page, ...parameters(page, raw)}
  }
  return missing
}

export function link(r: Route, patch: Params = {}) {
  if (r.key) return issueLink(r.key)
  const params = {...r.params, ...patch}
  const query = new URLSearchParams()
  for (const [key,value] of Object.entries(params)) if (value) query.set(key, value)
  const clean = parameters(r.page, query.toString()).params
  const suffix = new URLSearchParams(clean).toString()
  return "#/" + (r.page === "home" ? "" : r.page) + (suffix ? "?" + suffix : "")
}

export function resultMember(i: Issue, cutoff: string) {
  return i.outcome.status === "verified" || (!!i.listing_date && i.listing_date <= cutoff &&
    !["suspended", "withdrawn", "postponed"].includes(i.status))
}
export function group(i: Issue, cutoff: string): Group | undefined {
  if (!i.visible || resultMember(i, cutoff)) return
  switch (i.status) {
    case "upcoming": return i.opening_date ? "dated" : "awaiting"
    case "awaiting dates": return "awaiting"
    case "closed": case "listed": return "closed"
    case "postponed": case "suspended": return "paused"
    case "withdrawn": return "withdrawn"
  }
}
const fields: Record<string, (i: Issue) => string | number | null> = {
  priority:i => (i.status === "closing today" ? "0" : "1") + i.closing_date,
  name:i => i.name.toLowerCase(), closes:i => i.closing_date, opens:i => i.opening_date,
  size:i => i.issue_size_cr, date:i => i.listing_date, issue:i => i.outcome.final_issue_price,
  opening:i => i.outcome.listing_open_price, gain:i => i.outcome.listing_open_gain_rupees,
  pct:i => i.outcome.listing_open_gain_pct, overall:i => i.subscriptions.sub_overall.value,
  retail:i => i.subscriptions.sub_retail.value, qib:i => i.subscriptions.sub_qib.value, nii:i => i.subscriptions.sub_nii.value,
}
const compare = (a: string | number, b: string | number) => a < b ? -1 : a > b ? 1 : 0
export function select(doc: Publication, page: List, p: Params = {}) {
  const cutoff = dayIST(instant(doc.as_of))
  const sort = p.sort ?? defaultSort[page]
  const field = fields[sort]!
  const dir = (p.dir ?? defaultDir(sort)) === "asc" ? 1 : -1
  return doc.issues.filter(i => {
    if (!matches(i, p.q)) return false
    if (page === "results") {
      if (!resultMember(i,cutoff) || !i.listing_date || (p.from && i.listing_date < p.from) ||
        (p.to && i.listing_date > p.to)) return false
      const gain = i.outcome.listing_open_gain_rupees
      return !p.outcome || (gain === null ? p.outcome === "pending" :
        p.outcome === "verified" || p.outcome === (gain > 0 ? "gain" : gain < 0 ? "loss" : "flat"))
    }
    if ((p.minCr || p.maxCr) && (i.issue_size_cr === null ||
        (p.minCr && i.issue_size_cr < +p.minCr) || (p.maxCr && i.issue_size_cr > +p.maxCr))) return false
    if (page === "open") return i.visible && (i.status === "closing today" || (!p.closing && i.status === "open"))
    const category = group(i, cutoff)
    return category && (!p.group || category === p.group)
  }).sort((a,b) => {
    const x = field(a), y = field(b)
    const order = x === null || y === null ? Number(x === null) - Number(y === null) : dir * compare(x, y)
    return order || compare(a.issue_id, b.issue_id)
  })
}
export function paginate(rows: Issue[], requested?: string) {
  const pages = Math.max(1, Math.ceil(rows.length / 20))
  const page = Math.min(Number(requested ?? 1), pages)
  return {pages, page, shown:rows.slice((page - 1) * 20, page * 20)}
}
