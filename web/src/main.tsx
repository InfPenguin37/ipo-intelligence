import {useCallback, useEffect, useLayoutEffect, useMemo, useRef, useState, type MouseEvent} from "react"
import {createRoot} from "react-dom/client"
import {useReader} from "./useReader"
import {isList, issueLink, link, matches, route} from "./navigation"
import {Action, Context, context, Stamp, Warnings} from "./shared"
import {Icon, Mark} from "./icons"
import {Home} from "./Tables"
import {Lists, type Change} from "./Lists"
import {Detail} from "./Detail"
import {Guide} from "./Guide"
import "./style.css"

const pages = {home:"Home",open:"Open IPOs",upcoming:"Upcoming",results:"Listing results",methodology:"Methodology"}
const titles = {...pages,ipo:"IPO details",missing:"Page unavailable"}
history.scrollRestoration="manual"

function rememberPosition(id:string,link?:HTMLAnchorElement) {
  // Save only internal navigation coordinates. Multiple links can share a topic.
  const destination = !id && link ? link.hash : undefined
  const index = destination ? Array.from(document.links).filter(a=>a.hash===destination).indexOf(link!) : 0
  history.replaceState({...history.state,scroll:scrollY,row:id,destination,index},"")
}

function useNavigation() {
  const [current,set] = useState(()=>route(location.hash))
  const [entry,reset] = useState(0)
  const focus = useRef<"new"|"restore"|"page"|null>("new")
  const change:Change = useCallback((next,{replace,pager}={})=>{
    const hash = link(next)
    if (!replace && hash!==location.hash) {
      if (pager) {
        rememberPosition(pager)
        focus.current = "page"
      }
      history.pushState({internal:true,pageStart:!!pager},"",hash)
    } else history.replaceState(history.state,"",hash)
    set(next)
  },[])
  useEffect(()=>{
    const visit = ()=>{
      focus.current = history.state?.scroll !== undefined ? "restore" : history.state?.pageStart ? "page" : "new"
      reset(n=>n+1)
      set(route(location.hash))
    }
    // Hash traversal also fires popstate. A second handler would erase restored focus.
    window.addEventListener("popstate",visit)
    return ()=>window.removeEventListener("popstate",visit)
  },[])
  useLayoutEffect(()=>{
    document.title = titles[current.page]+" · IPO Intelligence"
    if (current.page!=="missing" && !current.error && location.hash!==link(current)) {
      history.replaceState(history.state,"",link(current))
    }
    if (!focus.current) return
    const action = focus.current
    focus.current = null
    const previous: {row:string,scroll:number,destination?:string,index:number} | null =
      action==="restore" ? history.state : null
    const anchor = previous?.row ? document.getElementById(previous.row) :
      previous?.destination ? Array.from(document.links).filter(a=>a.hash===previous.destination)[previous.index] : null
    // The previous page or row may have disappeared in a newer publication.
    if (action==="page" || (previous?.row && (!anchor || anchor.matches(":disabled")))) {
      const first = document.querySelector<HTMLAnchorElement>("#list-page tbody a")
      if (first) {
        first.focus({preventScroll:true})
        first.closest("table")?.scrollIntoView({block:"start"})
        return
      }
    }
    if (anchor?.closest("details")) anchor.closest("details")!.open=true
    const target = anchor?.getClientRects().length ? anchor : document.getElementById(current.params.topic || "content")
    target?.focus({preventScroll:true})
    if (previous) window.scrollTo(0,previous.scroll)
    else if (current.params.topic) target?.scrollIntoView()
    else window.scrollTo(0,0)
  },[current])
  function navigate(e:MouseEvent) {
    const a = (e.target as Element).closest("a")
    if (!a || !a.hash.startsWith("#/") || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    rememberPosition(a.closest("dialog") ? (a.classList.contains("choice")?"search":"menu") : a.id,a)
    if (a.closest("dialog")) a.closest("dialog")?.close()
    focus.current="new"
    reset(n=>n+1)
    change(route(a.hash))
  }
  return {current,change,entry,navigate}
}

function App() {
  const {phase,data,now,check} = useReader()
  const {current,change,entry,navigate} = useNavigation()
  const {page,key} = current
  const view = useMemo(()=>data && context(data.doc,now),[data,now])
  const ref = useRef<HTMLDialogElement>(null)
  const [panel,open] = useState<"menu"|"search"|null>(null)
  const [query,setQuery] = useState("")
  const issue = key ? data?.lookup(key) : undefined
  const close = useCallback(()=>{ref.current?.close();open(null);setQuery("")},[])
  useLayoutEffect(close,[entry,close])
  useEffect(()=>{
    function shortcut(e:KeyboardEvent) {
      if (e.key==="/" && !e.metaKey && !e.altKey && !e.ctrlKey && !(e.target as Element).closest("input,select") && !ref.current?.open) {
        e.preventDefault()
        open("search")
      }
    }
    document.addEventListener("keydown",shortcut)
    return ()=>document.removeEventListener("keydown",shortcut)
  },[])
  useLayoutEffect(()=>{
    if (panel) {
      ref.current?.showModal()
      ref.current?.querySelector("input")?.focus()
    }
  },[panel])
  const nav = Object.entries(pages).map(([k,name])=>
    <a className="navlink" key={k} href={k==="home"?"#/":"#/"+k} aria-current={page===k?"page":undefined}>{name}</a>)
  const hits = panel==="search" && data ? data.doc.issues.filter(i=>matches(i,query)) : []
  return <div onClick={navigate}>
    <a className="skip" href="#content" onClick={e=>{e.preventDefault();document.getElementById("content")?.focus()}}>Skip to content</a>
    <header>
      <div className="review"><div className="wrap spread">
        <div className="flex"><strong><Icon name="eye"/> Fictional preview</strong>
          {data ? <span className="clock">As of <Stamp at={data.doc.as_of}/></span> :
            phase==="checking" && <span className="clock">Awaiting data cutoff</span>}</div>
        <button onClick={check} aria-disabled={phase==="checking"}>{phase==="checking"?"Checking…":phase==="unavailable"?"Retry":"Check for updates"}</button>
      </div></div>
      <div className="mast"><div className="nav wrap">
        <a className="logo" href="#/"><Mark/>IPO Intelligence</a>
        <nav aria-label="Primary" className="menu">{nav}</nav>
        <div className="flex">
          <button className="search" id="search" aria-label="Search IPOs" aria-keyshortcuts="/" aria-haspopup="dialog" onClick={()=>open("search")}>
            <Icon name="search"/><span>Search IPOs</span><kbd aria-hidden="true">/</kbd></button>
          <button id="menu" className="icon" aria-label="Open navigation" aria-haspopup="dialog" onClick={()=>open("menu")}><Icon name="menu"/></button>
        </div>
      </div></div>
    </header>
    <div role="status" className="sr">{phase==="ready"?"Publication checked":phase==="checking"?"Checking publication":
      phase==="offline"?"Offline. Showing the last accepted data.":"Publication unavailable"}</div>
    <main className="wrap" id="content" tabIndex={-1} aria-busy={!data && phase==="checking" && page!=="methodology"}>
      {phase==="offline" && <aside className="notice">Offline or timed out. Showing the last accepted data in this tab. Check again when connected.</aside>}
      <Context.Provider value={view??null}>
        {view && <Warnings/>}
        {page==="methodology" ? <Guide/> : page==="missing" || (data && page==="ipo" && !issue) ?
          <div className="panel empty"><h1>Page unavailable</h1><p>This link is unknown or the IPO is no longer published.</p>
            <button className="control" onClick={()=>open("search")}>Search all IPOs</button><Action href="#/">Back to Home</Action></div> :
          !data ? <div className="panel empty"><h1>{phase==="checking"?"Loading publication…":"Publication unavailable"}</h1>
            {phase!=="checking" && <p>Use Retry to check again. Current offers cannot be confirmed.</p>}
            <Action href="#/methodology">Methodology</Action></div> :
          isList(page) ? <Lists key={entry} current={current} change={change} page={page}/> :
          issue ? <Detail key={issue.issue_id} i={issue} search={()=>open("search")}/> : <Home/>}
      </Context.Provider>
    </main>
    <footer className="wrap spread"><p className="sub">Indian mainboard IPOs · Fictional preview · All times in IST</p>
      <Action href="#/methodology">Methodology</Action></footer>
    <dialog ref={ref} aria-labelledby="popup" onCancel={close} onKeyDown={e=>{if(e.key==="Escape"){e.preventDefault();close()}}}>
      <div className="cap spread"><h2 id="popup">{panel==="menu"?"Navigation":"Search all IPOs"}</h2>
        <button className="icon" aria-label="Close" onClick={close}><Icon name="close"/></button></div>
      {panel==="menu" ? <nav aria-label="Mobile">{nav}</nav> : panel==="search" && (data ? <>
        <div className="line"><label>Issuer name or ID<input type="search" maxLength={100} autoComplete="off" value={query}
          onChange={e=>setQuery(e.target.value)}/></label><small role="status">{hits.length} matching IPOs</small></div>
        {hits.map(i=><a className="choice" key={i.issue_id} href={issueLink(i.issue_id)}>{i.name}<small>{i.issue_id}</small></a>)}
      </> : <p className="line">Publication unavailable</p>)}
    </dialog>
  </div>
}
createRoot(document.getElementById("root")!).render(<App/>)
