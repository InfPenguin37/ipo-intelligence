import {useEffect, useState} from "react"
import {date, gainPercent} from "./format"
import {defaultDir, defaultSort, groups, group, link, outcomes, paginate, route, select, sorts,
  type Route, type List} from "./navigation"
import {Action, activate, Heading, Issuer, Stamp, status, useView, Withheld} from "./shared"
import {Grid} from "./Tables"

export type Change = (next: Route, options?: {replace?:boolean, pager?:string}) => void
type Props = {current:Route, page:List, change:Change}
function Summary() {
  const {doc} = useView()
  const s = doc.results
  return <section className="panel pad stack">
    <h2>All published results</h2>
    <p className="sub">{s.start_date ? date(s.start_date)+" – "+date(s.end_date) : "No verified period"} · Cutoff <Stamp at={doc.as_of}/></p>
    <dl className="totals">{Object.entries({Verified:s.verified,"Due pending":s.pending,Positive:s.positive,
      Negative:s.negative,Flat:s.flat,Mean:gainPercent(s.mean_pct),Median:gainPercent(s.median_pct)})
      .map(([label,n])=><div key={label}><dt>{label}</dt><dd>{n}</dd></div>)}</dl>
    <p className="sub">Mean and median use {s.percentage_count} defined percentages. Pending listings are due at the cutoff and have no verified result. Filters affect only the history below.</p>
    <Action href="#/methodology?topic=benchmark">How opening gains are measured</Action>
  </section>
}
const options = (values: Record<string,string>) => Object.entries(values).map(([key,label])=>
  <option key={key} value={key}>{label}</option>)

function Controls({current, page, change}:Props) {
  const {old} = useView()
  const p = current.params
  const result = page==="results"
  const sort = p.sort ?? defaultSort[page]
  const direction = p.dir ?? defaultDir(sort)
  const [lo,hi] = result ? ["from","to"] as const : ["minCr","maxCr"] as const
  const [range,setRange] = useState({[lo]:p[lo]??"",[hi]:p[hi]??""})
  const [error,setError] = useState(current.error)
  const [query,setQuery] = useState(p.q ?? "")
  function update(patch:Route["params"],replace=false) {
    change(route(link(current,{...patch,page:undefined})), {replace})
  }
  function edit(key:string,value:string) {
    const values = {...range,[key]:value}
    setRange(values)
    const candidate = route("#/"+page+"?"+new URLSearchParams(values))
    setError(candidate.error)
    if (!candidate.error) update({[lo]:values[lo], [hi]:values[hi]},true)
  }
  return <section aria-label="Filter and sort" className="panel pad stack block">
    <div className="toolbar">
      <label className="wide">Search {result?"listings":"IPOs"}
        <input type="search" placeholder="Company name or ID" autoComplete="off" maxLength={100} value={query}
          onChange={e=>{setQuery(e.target.value);update({q:e.target.value},true)}}/></label>
      {result ? <label>Outcome<select value={p.outcome??""} onChange={e=>update({outcome:e.target.value})}>
        <option value="">All outcomes</option>{options(outcomes)}</select></label> :
        page==="open" ? <label>Closing<select value={p.closing??""} onChange={e=>update({closing:e.target.value})}>
          <option value="">All offers</option><option value="today">{old?"At cutoff":"Closing today"}</option></select></label> :
        <label>Group<select value={p.group??""} onChange={e=>update({group:e.target.value})}>
          <option value="">All groups</option>{options(groups)}</select></label>}
      {[lo,hi].map(k=><label key={k}>{result ? (k===lo?"Listed from":"Listed to") : (k===lo?"Min ₹ crore":"Max ₹ crore")}
        <input type={result?"date":"number"} step={result?1:"any"} value={range[k]} aria-invalid={!!error}
          onChange={e=>edit(k,e.target.value)}/></label>)}
      <label>Sort by<select value={sort} onChange={e=>update({sort:e.target.value,dir:undefined})}>{options(sorts[page])}</select></label>
      <button id="sort-direction" className="control" onClick={()=>update({dir:direction==="asc"?"desc":"asc"})}>
        {direction==="asc"?"↑ Ascending":"↓ Descending"}</button>
      <button id="clear-filters" className="control" onClick={()=>{setQuery("");setRange({[lo]:"",[hi]:""});setError(undefined)
        change({page,params:{}})}}>Clear all</button>
    </div>
    {error && <p role="alert" className="warn">{error} Showing the last valid results.</p>}
  </section>
}

export function Lists(props:Props) {
  const {current,page,change} = props
  const {doc,old,asOf,overdue,partial,failed} = useView()
  const p = current.params
  const rows = select(doc,page,p)
  const total = page==="results" ? undefined : select(doc,page).length
  const dated = page==="upcoming"?rows.filter(i=>group(i,asOf)==="dated"):rows
  const {shown,pages,page:n} = paginate(dated,p.page)
  function turnPage(number:number, pager:string) {
    change(route(link(current,{page:String(number)})), {pager})
  }
  useEffect(()=>{
    // Clamping after a publication change must not move focus or push history.
    if (Number(p.page??1)!==n) change(route(link(current,{page:String(n)})),{replace:true})
  },[p.page,n,change,current])
  const title = page==="results"?"Listing results":page==="open"?"Open IPOs":"Upcoming IPOs"
  const sort = p.sort ?? defaultSort[page]
  const sortLabel = Object.entries(sorts[page]).find(([key])=>key===sort)?.[1]
  const direction = (p.dir ?? defaultDir(sort))==="asc" ? "ascending" : "descending"
  return <>
    <Heading count={!total && (overdue || partial || failed || old) ? undefined : total}>{title}{old && page!=="results" && " as of "+date(asOf)}</Heading>
    {page==="results" && <><Summary/><h2 className="block">Listing history</h2></>}
    <Controls {...props}/>
    <p className="line sub" role="status">{rows.length} matching {rows.length===1?"IPO":"IPOs"}{page==="upcoming" && " across schedule groups"}
      <span className="sr"> · Sorted by {sortLabel}, {direction}. Page {n} of {pages}.</span>
      {page==="results" && " · Pending dates are expected. Prices in ₹ per share."}</p>
    {!rows.length && <div className="panel empty"><h2>No matching IPOs in this publication</h2>
      <p>Clear filters or search for a different name.</p></div>}
    {!!shown.length && <section className="panel" id="list-page">
      {page==="upcoming" && <div className="cap"><h2>Announced openings</h2></div>}
      <Grid rows={shown} mode={page}/>
      {pages>1 && <nav className="spread pager" aria-label="Pages">
        <button id="page-previous" className="control" disabled={n===1}
          onClick={e=>turnPage(n-1,e.currentTarget.id)}>Previous</button>
        Page {n} of {pages}
        <button id="page-next" className="control" disabled={n===pages}
          onClick={e=>turnPage(n+1,e.currentTarget.id)}>Next</button>
      </nav>}
    </section>}
    {page==="upcoming" && Object.entries(groups).map(([key,title])=>{
      const members = rows.filter(i=>group(i,asOf)===key)
      return key!=="dated" && members.length>0 && <section className="panel block" key={key}>
        <div className="cap"><h2>{title}</h2></div>{members.map(i=>
          <div className="line spread clickable" key={i.issue_id} onClick={activate}>
            <Issuer i={i}>{status(i,old,asOf)}</Issuer><span>Expected listing · {date(i.listing_date)}</span>
          </div>)}</section>
    })}
    {page==="results" && <Withheld accuracy/>}
  </>
}
