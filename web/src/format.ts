import {type Issue} from "./publication"

export const missing = "Not reported"
export const restricted = "Not available for publication"
const day = new Intl.DateTimeFormat("en-IN",{timeZone:"Asia/Kolkata",day:"numeric",month:"short",year:"numeric"})
const hour = new Intl.DateTimeFormat("en-IN",{timeZone:"Asia/Kolkata",hourCycle:"h23",hour:"2-digit",minute:"2-digit"})
export const date = (s: string|null) => s ? day.format(new Date(s + "T00:00:00+05:30")) : missing
export const when = (s?: string|null, compact=false) => s ?
  (compact ? "" : day.format(new Date(s)) + ", ") + hour.format(new Date(s)) + " IST" : missing
export const capital = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
export const tone = (n: number|null) => n === null || n === 0 ? "" : n > 0 ? "gain" : "loss"
export const signWord = (n: number|null) => n === null ? "Pending" : n === 0 ? "Flat" : n > 0 ? "Gain" : "Loss"
export function num(n: number, unit="", digits=2, signed=false) {
  const v = Math.abs(n)
  const sign = n < 0 ? "−" : signed && n > 0 ? "+" : ""
  const tiny = v > 0 && v < 0.01
  const value = tiny ? v.toLocaleString("en-IN",{maximumSignificantDigits:3,notation:v < 1e-6 ? "scientific" : "standard"})
    : v.toLocaleString("en-IN",{minimumFractionDigits:digits,maximumFractionDigits:2})
  return sign + (unit === "₹" ? "₹" + value : value + unit)
}
// Use the precision of the two quotes to display the publisher's gain. The
// difference can contain floating-point noise beyond the last quoted place.
function quotePlaces(n:number) {
  const [base="", exponent="0"] = Math.abs(n).toString().split("e")
  return Math.max(2, (base.split(".")[1]?.length ?? 0) - Number(exponent))
}

function rupees(n:number, places:number, signed=false) {
  const sign = n < 0 ? "−" : signed && n > 0 ? "+" : ""
  const v = Math.abs(n)
  // Beyond the portable Intl fraction limit, keep the nonzero value visible.
  const text = places > 20 && quotePlaces(n) > 20 ? v.toString() : v.toLocaleString("en-IN", {
    minimumFractionDigits:2, maximumFractionDigits:Math.min(20, places),
  })
  return sign + "₹" + text
}

export const money = (n:number|null) => n === null ? missing : rupees(n, quotePlaces(n))
type Prices = Pick<Issue["outcome"], "listing_open_price" | "final_issue_price" | "listing_open_gain_rupees">
export function gainPerShare(o:Prices) {
  const {listing_open_price:open, final_issue_price:issue, listing_open_gain_rupees:amount} = o
  if (amount === null || open === null || issue === null) return "Unavailable"
  return rupees(amount, Math.max(quotePlaces(open), quotePlaces(issue)), true)
}
export const gainPercent = (n:number|null) => n === null ? "Unavailable" : num(n,"%",2,true)
export const crore = (n:number|null) => n === null ? missing : num(n,"₹",Number.isInteger(n)?0:2) + " crore"
export function band({price_band_low:low,price_band_high:high}:Issue) {
  if (low === null) return high === null ? missing : "Up to " + num(high,"₹",0)
  return high === null ? "From " + num(low,"₹",0) : num(low,"₹",0) + " – " + num(high,"₹",0)
}
export function reason(o:Issue["outcome"]) {
  if (o.status === "invalid_latest_outcome") return "Verified opening result unavailable"
  return o.reason && ({
    undefined_percentage:"Percentage undefined because the final issue price is zero.",
    missing_listing_date:"Listing date not reported", not_due:"Listing not due at this cutoff",
    unconfirmed_venue:"Exchange not confirmed", missing_nse_open:"Awaiting NSE opening price",
    missing_bse_open:"Awaiting BSE opening price", missing_final_issue_price:"Awaiting final issue price",
    outcome_pending:"Awaiting verification", invalid_latest_outcome:"Verified opening result unavailable",
    rights_withheld:restricted,
  })[o.reason]
}
