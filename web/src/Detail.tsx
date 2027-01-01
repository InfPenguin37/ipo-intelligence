import type {MouseEventHandler, ReactNode} from "react"
import type {Issue} from "./publication"
import {band, capital, crore, date, gainPerShare, gainPercent, missing, money, num, reason, restricted, signWord, tone} from "./format"
import {Icon} from "./icons"
import {session} from "./freshness"
import {Action, Back, categories, Coverage, Demand, keys, Stamp, status, useView, Withheld} from "./shared"

function Facts({rows}:{rows:Record<string,ReactNode>}) {
  return <dl className="facts">{Object.entries(rows).map(([title,value])=>
    <div key={title}><dt>{title}</dt><dd>{value}</dd></div>)}</dl>
}
function Result({i}:{i:Issue}) {
  const o = i.outcome
  const n = o.listing_open_gain_rupees
  const price = (v:number|null) => v===null && o.reason==="rights_withheld" ? restricted : money(v)
  return <section className={"panel pad stack block "+(o.status==="verified"?"calculation":"")}>
    {o.status==="verified" ? <>
      <h2>{o.listing_open_exchange} opening result</h2>
      <div className="formula">{money(o.listing_open_price)} − {money(o.final_issue_price)} = <strong className={tone(n)}>{gainPerShare(o)}</strong></div>
      <p>{signWord(n)} per share · <b className={tone(o.listing_open_gain_pct)}>
        {o.listing_open_gain_pct===null ? reason(o) : gainPercent(o.listing_open_gain_pct)}</b></p>
      <p className="sub">Opening price minus final issue price · Verified <Stamp at={o.verified_at}/></p>
    </> : <>
      <h2>Opening result</h2><p className="warn">{reason(o)}</p>
      {o.listing_open_exchange && <p>{o.listing_open_exchange} benchmark · Final price {price(o.final_issue_price)} · Open {price(o.listing_open_price)}</p>}
      {!o.listing_open_exchange && o.final_issue_price!==null && <p>Final issue price · {money(o.final_issue_price)} per share</p>}
      {i.exchanges.length===2 && <p>Dual listing. Only the NSE opening price counts.</p>}
    </>}
    <Action href="#/methodology?topic=benchmark">How listing gains work</Action>
  </section>
}
const terms:Record<string,string> = {
  name:"Name",opening_date:"Opens",closing_date:"Closes",listing_date:"Listing date",exchanges:"Exchanges",
  issue_size_cr:"Issue size",price_band_low:"Band floor",price_band_high:"Band ceiling",source_status:"Status",
  final_issue_price:"Final issue price",listing_open_price:"Opening price",
}
function Sources({i}:{i:Issue}) {
  return <details className="rule"><summary id="sources">Sources and times <Icon name="down"/></summary><div className="stack sub">
    {"calendar_receipts" in i ? Object.entries(i.calendar_receipts).map(([key,r])=>
      <p key={key}>{terms[key]} · {r.source} · Observed <Stamp at={r.observed_at}/>{r.carried && " · Carried"}
        {r.ingested_at && <> · Recorded <Stamp at={r.ingested_at}/></>}</p>)
      : <p>{i.calendar_source} · Individual calendar receipt times unavailable in this format</p>}
    {Object.entries(i.outcome.field_receipts).map(([key,r])=><p key={key}>
      {terms[key]} · {r.source} · Observed <Stamp at={r.observed_at}/>{r.carried && " · Carried"}</p>)}
    {i.schedule && <p>Sessions · {i.schedule.source} · Observed <Stamp at={i.schedule.observed_at}/></p>}
    <Action href="#/methodology?topic=coverage">What the sources cover</Action>
  </div></details>
}
function Milestones({i}:{i:Issue}) {
  const roles = {daily_close:"Daily close",final:"Final close",opening:"Opening"}
  return <section className="panel block"><div className="line stack">
    <h2>Subscription milestones</h2>
    <p className="sub">Only reported events are shown. Missing readings and intervening days are gaps.</p>
  </div>
    {i.milestones.length ? <table className="grid milestones"><caption className="sr">Reported subscription events</caption><thead><tr><th scope="col">Event</th>
      {keys.map(k=><th key={k} scope="col">{categories[k]}</th>)}</tr></thead>
      <tbody>{i.milestones.map((m,index)=><tr key={m.event_at}>
        <td><b>{m.roles.map(r=>roles[r]).join(" · ")}</b><small><Stamp at={m.event_at}/></small></td>
        {keys.map(k=>{
          const f = m.fields[k]
          return <td key={k}><span className="cell-label">{categories[k]}</span>
            {!f ? <small>{missing}</small> : <><strong>{num(f.value,"×")}</strong>{f.carried && <small>Carried</small>}
              <details><summary id={`times-${index}-${k}`}>Times <Icon name="down"/></summary><small>{f.source}<br/>
                Published <Stamp at={f.published_at}/><br/>Observed <Stamp at={f.observed_at}/><br/>
                Recorded <Stamp at={f.ingested_at}/></small></details></>}</td>
        })}
      </tr>)}</tbody></table> : <p className="line">No milestones reported.</p>}
  </section>
}
function Financials({i}:{i:Issue}) {
  const fields = {"Total income":i.financials.latest_total_income_cr, "Profit after tax (PAT)":i.financials.latest_annual_pat_cr,
    "Net worth":i.financials.latest_net_worth_cr}
  return <section className="panel pad block stack"><h2>Financials</h2>
    {!!i.data_quality.length && <p className="warn">Incomplete financial statement</p>}
    <dl className="facts">{Object.entries(fields).map(([title,f])=><div key={title}><dt>{title}</dt>
      <dd>{f.value===null ? (f.availability==="missing"?missing:restricted) : <>
        {f.unit ? crore(f.value) : num(f.value)+" · Unit unknown"}
        <small>{f.period || "Period unknown"} · {f.basis ? capital(f.basis) : "Basis unknown"}</small>
        <small>{f.source} · <Stamp at={f.observed_at}/>{f.carried && " · Carried"}</small></>}</dd>
    </div>)}</dl>
  </section>
}

export function Detail({i,search}:{i:Issue,search:MouseEventHandler<HTMLButtonElement>}) {
  const {old,asOf,now} = useView()
  const early = i.status==="listed" || i.status==="closed"
  const settled = i.outcome.status==="verified"
  const state = session(i,now)
  return <>
    <div className="spread"><Back/><button id="change-ipo" className="action" onClick={search} aria-haspopup="dialog">Change IPO <Icon name="search"/></button></div>
    <div className="detail-head stack">
      <div className="flex sub"><span className={i.status==="closing today" && !old ? "tag amber":"tag"}>{status(i,old,asOf)}</span>
        {i.exchanges.join(", ")}{!i.visible && " · Outside current discovery"}</div>
      <h1>{i.name}</h1>
      {(i.status==="open" || i.status==="closing today") && <p className="lead">
        {old?"Scheduled close":"Closes"} <b>{date(i.closing_date)}</b> · Overall subscription <Demand i={i} k="sub_overall"/></p>}
      <Coverage/>
    </div>
    {early && <Result i={i}/>}
    <div className="split block">
      <section className="panel pad stack"><h2>Offer timeline</h2>
        <Facts rows={{Opens:date(i.opening_date),"Scheduled close":date(i.closing_date),
          [settled?"Listing date":"Expected listing"]:date(i.listing_date),
          Exchanges:i.exchanges.join(", ") || missing,"Price band / share":band(i),"Issue size":crore(i.issue_size_cr),"Offer ID":i.issue_id}}/>
        <Sources i={i}/>
      </section>
      <section className="panel pad stack"><h2>Subscription demand</h2>
        <p className="sub">{state==="active"?"Within a documented session":state==="outside"?"Last reported · Outside session":"Last reported · Session timing unknown"}</p>
        <Facts rows={Object.fromEntries(keys.map(k=>[categories[k],<Demand i={i} k={k} detail/>]))}/>
        <Action id="subscription-help" href="#/methodology?topic=freshness">Reading subscription times</Action>
      </section>
    </div>
    {!early && <Result i={i}/>}
    <Milestones i={i}/><Financials i={i}/><Withheld/>
  </>
}
