import {type ReactNode} from "react"
import type {Issue} from "./publication"
import {band, crore, date, money, restricted, reason, signWord, tone, gainPerShare, gainPercent} from "./format"
import {group, select, type List} from "./navigation"
import {Icon} from "./icons"
import {Action, activate, categories, Closing, Demand, Heading, Issuer, keys, useView} from "./shared"

type Column = {name:string, render:(i:Issue)=>ReactNode, style?:string}
const size:Column = {name:"Issue size",style:"num size-cell",render:i=>crore(i.issue_size_cr)}
const price:Column = {name:"Price band",style:"num",render:band}
const opens:Column = {name:"Opens",render:i=>date(i.opening_date)}
const closes:Column = {name:"Closes",style:"close-cell",render:i=><Closing i={i}/>}
const upcoming:Column[] = [opens,{name:"Closes",render:i=>date(i.closing_date)},
  {name:"Expected listing",render:i=>date(i.listing_date)},price,size]
function priceFact(i:Issue,n:number|null) {
  return n===null && i.outcome.reason==="rights_withheld" ? restricted : money(n)
}
const results:Column[] = [
  {name:"Listing date",render:i=><>{date(i.listing_date)}<small>{i.outcome.listing_open_exchange ?? "Exchange unconfirmed"}</small></>},
  {name:"Issue / share",style:"num",render:i=>priceFact(i,i.outcome.final_issue_price)},
  {name:"Open / share",style:"num",render:i=>priceFact(i,i.outcome.listing_open_price)},
  {name:"Gain / share",style:"num",render:i=><Change i={i}/>},
  {name:"Gain %",style:"num",render:i=><Change i={i} pct/>},
]
function Change({i,pct=false}:{i:Issue,pct?:boolean}) {
  const o = i.outcome
  if (o.status!=="verified") return pct ? "Unavailable" : <><b>Pending</b><small>{reason(o)}</small></>
  const n = pct ? o.listing_open_gain_pct : o.listing_open_gain_rupees
  return <span className={tone(n)}><b>{pct ? gainPercent(n) : gainPerShare(o)}</b>
    {!pct && <small>{signWord(n)}</small>}{n===null && <small>Undefined at ₹0</small>}</span>
}
const demand:Column[] = keys.map(k=>({name:categories[k],style:"num demand",render:i=><Demand i={i} k={k}/>}))
export function Grid({rows,mode}:{rows:Issue[],mode:List|"home"}) {
  const {old} = useView()
  const columns = mode==="results"?results:mode==="upcoming"?upcoming:mode==="open"?
    [closes,price,size,...demand]:[closes,price,size,{...demand[0]!,name:"Subscribed"}]
  return <table className={"grid "+(mode==="open"?"offers full":mode==="home"?"offers":mode)}>
    <caption className="sr">{mode==="results"?"Listing history · Prices in ₹ per share":mode==="upcoming"?"Announced IPOs":"Open IPOs"}</caption>
    <thead><tr><th scope="col">Company</th>{columns.map(c=><th scope="col" key={c.name} className={c.style}>{c.name}</th>)}
      <th className="go" aria-label="Details"/></tr></thead>
    <tbody>{rows.map(i=><tr className="clickable" key={i.issue_id} onClick={activate}>
      <td><Issuer i={i}>{mode==="open" && "Opens "+date(i.opening_date)}</Issuer></td>{columns.map(c=><td key={c.name} className={c.style}>
        {!(c===closes && (old || i.status==="closing today")) && <span className="cell-label">{c.name}</span>}
        {c.render(i)}</td>)}
      <td className="go"><Icon name="right"/></td>
    </tr>)}</tbody>
  </table>
}
export function Home() {
  const {doc,old,asOf,overdue,partial,failed,today} = useView()
  const open = select(doc,"open")
  const next = select(doc,"upcoming").filter(i=>group(i,asOf)==="dated" && i.opening_date!>today).slice(0,3)
  const recent = select(doc,"results",{outcome:"verified"}).slice(0,3)
  const uncertain = old || overdue || partial || failed
  return <>
    <Heading count={open.length || !uncertain ? open.length : undefined}
      action={open.length>5 && <Action href="#/open">View all {open.length} IPOs</Action>}>
      {old?"Open as of "+date(asOf):"Open mainboard IPOs"}</Heading>
    <div className="panel">{open.length ? <Grid rows={open.slice(0,5)} mode="home"/> :
      <div className="empty"><h2>{uncertain?"Current open offers cannot be confirmed":"No open IPOs in this calendar"}</h2>
        <Action id="browse-announced" href="#/upcoming">Browse announced offers</Action></div>}</div>
    <div className="split block secondary">
      <section className="panel"><div className="cap spread"><h2><Icon name="calendar"/>{uncertain?"Announced openings":"Next openings"}</h2>
        <Action href="#/upcoming">View all</Action></div>
        {uncertain ? <p className="line">The next opening cannot be confirmed from this calendar.</p> :
          !next.length ? <p className="line">No future openings announced in this calendar.</p> :
            next.map(i=><div key={i.issue_id} className="line spread clickable" onClick={activate}>
              <Issuer i={i}/><b>{date(i.opening_date)}</b></div>)}
      </section>
      <section className="panel"><div className="cap spread"><h2><Icon name="results"/>Recent listing gains</h2>
        <Action href="#/results">View all</Action></div>
        {!recent.length && <p className="line">No verified openings in this publication.</p>}
        {recent.map(i=><div key={i.issue_id} className="line spread clickable" onClick={activate}>
          <Issuer i={i}>{i.outcome.listing_open_exchange} · {date(i.listing_date)}</Issuer>
          <div className={"recent "+tone(i.outcome.listing_open_gain_rupees)}>
            <b>{gainPercent(i.outcome.listing_open_gain_pct)}</b><span>{signWord(i.outcome.listing_open_gain_rupees)} · {gainPerShare(i.outcome)} / share</span>
          </div></div>)}
      </section>
    </div>
  </>
}
