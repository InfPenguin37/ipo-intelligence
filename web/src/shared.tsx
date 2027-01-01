import {createContext, useContext, type ReactNode, type MouseEvent} from "react"
import type {Issue, Publication} from "./publication"
import {calendar, stale, session} from "./freshness"
import {issueLink} from "./navigation"
import {dayIST, instant} from "./time"
import {capital,date,when,num,missing,restricted} from "./format"
import {Icon} from "./icons"

export function context(doc: Publication, now: bigint) {
  const names = new Set<string>(), duplicates = new Set<string>()
  for (const i of doc.issues) {
    if (names.has(i.name)) duplicates.add(i.name)
    names.add(i.name)
  }
  const timing = calendar(doc,now)
  return {doc, now, duplicates, ...timing, old:timing.today > timing.asOf}
}
export const Context = createContext<ReturnType<typeof context> | null>(null)
export const useView = () => useContext(Context)!
export function Stamp({at,compact=false}:{at?:string|null,compact?:boolean}) {
  return at ? <time dateTime={at} title={at}>{when(at,compact)}</time> : <>{missing}</>
}
export function Action({id,href,children}:{id?:string,href:string,children:ReactNode}) {
  return <a id={id} className="action" href={href}>{children}<Icon name="arrow"/></a>
}
export function Back() {
  return history.state?.internal ? <button id="back" className="action" onClick={()=>history.back()}><Icon name="back"/>Back</button>
    : <Action href="#/">Back to Home</Action>
}
export function Coverage() {
  const {doc,today} = useView()
  const f = doc.freshness
  const sameDay = f.calendar_attempt_at && dayIST(instant(f.calendar_attempt_at))===today
  return <details className="coverage">
    <summary id="calendar"><Icon name="clock"/> <span>Calendar <span className="checked">{f.calendar_attempt_result ?? "unknown"} · </span>
        {sameDay && <span className="full-date">{date(today)}, </span>}<Stamp at={f.calendar_attempt_at} compact={!!sameDay}/></span> <Icon name="down"/></summary>
    <p>Last complete calendar · <Stamp at={f.calendar_full_at}/></p>
    <p>Data as of <Stamp at={doc.as_of}/> · Published <Stamp at={doc.published_at}/></p>
    <p>Activation · {doc.schema_version===2 ? <Stamp at={doc.activated_at}/> : "Unverified in this format"}</p>
    {doc.next_refresh_at && <p>Planned refresh · <Stamp at={doc.next_refresh_at}/></p>}
    <Action id="calendar-help" href="#/methodology?topic=freshness">How updates work</Action>
  </details>
}
export function Warnings() {
  const {overdue,partial,failed,old,asOf,doc} = useView()
  if (!overdue && !partial && !failed && !old) return null
  return <aside className="notice">
    {old && <strong>Older publication · Offer status and counts are as of {date(asOf)}. Current availability is unknown. </strong>}
    {partial && <strong>Partial calendar · Some IPOs may be missing. </strong>}
    {failed && <strong>Latest calendar check failed. </strong>}
    {overdue && <strong>Calendar overdue. </strong>}
    Last complete calendar · <Stamp at={doc.freshness.calendar_full_at}/>. <a id="warning-help" href="#/methodology?topic=freshness">What this means</a>
  </aside>
}
export function Heading({children,count,action}:{children:ReactNode,count?:number,action?:ReactNode}) {
  return <div className="spread heading"><div><h1>{children} {count !== undefined && <span className="count">{count}</span>}</h1>
    <Coverage/></div>{action}</div>
}
export function status(i:Issue,old:boolean,asOf:string) {
  if (old && ["open","closing today","upcoming"].includes(i.status)) {
    return (i.status==="upcoming"?"Upcoming":"Open")+" as of "+date(asOf)
  }
  return i.status==="closed"?"Bidding closed":capital(i.status)
}
export function Issuer({i,children}:{i:Issue,children?:ReactNode}) {
  const {duplicates} = useView()
  const initials = i.name.split(/\s+/).slice(0,2).map(w=>[...w][0]).join("")
  return <div className="issuer"><span aria-hidden="true" className={"badge c"+((Number(i.issue_id.slice(-2).replace(":",""))+5)%6)}>{initials}</span>
    <div><a id={"row-"+i.issue_id} href={issueLink(i.issue_id)}>{i.name}{duplicates.has(i.name) && " · "+i.issue_id}</a>
      {children && <small>{children}</small>}</div></div>
}
export function activate(e:MouseEvent<HTMLElement>) {
  if (!(e.target as Element).closest("a,button,summary") && !getSelection()?.toString()) {
    e.currentTarget.querySelector("a")?.click()
  }
}
export function Closing({i}:{i:Issue}) {
  const {old} = useView()
  return !old && i.status==="closing today" ? <span className="tag amber"><Icon name="clock"/>Closing today</span>
    : <>{old ? "Scheduled close " : ""}{date(i.closing_date)}</>
}
export const categories = {sub_overall:"Overall",sub_retail:"Retail",sub_qib:"QIB",sub_nii:"NII"}
export const keys = Object.keys(categories) as (keyof typeof categories)[]
export function Demand({i,k,detail=false}:{i:Issue,k:keyof typeof categories,detail?:boolean}) {
  const {now,today} = useView()
  const f = i.subscriptions[k]
  if (f.value === null) return <span className="sub">{f.availability==="missing" ? missing : restricted}</span>
  const active = session(i,now)==="active"
  const flags = [f.carried && "Carried", stale(i,f.observed_at,now) && "Stale", !active && "Last reported"].filter(Boolean)
  return <><strong>{num(f.value,"×")}</strong>
    <small>{detail && f.source+" · "}<Stamp at={f.observed_at} compact={!detail && dayIST(instant(f.observed_at))===today}/></small>
    {!!flags.length && <small className="warn">{flags.join(" · ")}</small>}</>
}
export function Withheld({accuracy=false}:{accuracy?:boolean}) {
  return <section className="panel pad stack block"><h2>{accuracy?"Forecast accuracy":"Listing gain forecast"}</h2>
    <p><strong>Unavailable.</strong> {accuracy ? "No forecasts are published for comparison. The results here measure actual listing gains."
      : "Forecasts are paused while the method is evaluated. The figures on this page are reported observations."}</p>
    <Action href="#/methodology?topic=forecasts">About forecasts</Action></section>
}
