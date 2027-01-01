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

// A conditional link with its own ID must not renumber the other links.
const linksTo = (hash:string) => Array.from(document.links).filter(a=>!a.id && a.hash===hash)
const readingControls = "main :is(a,button:enabled,summary)"
function positionOf(element:Element|null) {
  // Store navigation coordinates only. Several help links can share one topic.
  const row = element?.id ?? ""
  const link = !row && element instanceof HTMLAnchorElement ? element : null
  return {scroll:scrollY, row, destination:link?.hash, index:link ? linksTo(link.hash).indexOf(link) : 0}
}
type Position = ReturnType<typeof positionOf>

function shortcutPosition() {
  const active = document.activeElement
  if (active?.matches("a,button,summary")) return positionOf(active)
  // Scrolling without tabbing leaves focus on the whole page. Bookmark a
  // visible control in the reading area, not the top of the page.
  const controls = document.querySelectorAll(readingControls)
  const visible = Array.from(controls).find(el=>{
    const rect = el.getBoundingClientRect()
    return rect.height>0 && rect.top>=0 && rect.bottom<=innerHeight
  })
  return positionOf(visible ?? document.getElementById("search"))
}

function rememberPosition(position:Position) {
  history.replaceState({...history.state,...position},"")
}

function openerAt({row,destination,index}:Position) {
  const el = row ? document.getElementById(row) : destination ? linksTo(destination)[index] : null
  if (!el || el.matches(":disabled")) return null
  if (el instanceof HTMLAnchorElement) {
    const details = el.closest("details")
    if (details) details.open=true
  }
  if (el.getClientRects().length) return el
  // A breakpoint change can replace the navigation control during a visit.
  if (row==="menu") return document.querySelector<HTMLElement>(".menu [aria-current=page]") ?? document.getElementById("search")
  if (el.closest(".menu")) return document.getElementById("menu")
  return null
}

function useNavigation(close:()=>void,dialogOrigin?:Position) {
  const [current,set] = useState(()=>route(location.hash))
  const [entry,reset] = useState(0)
  const focus = useRef<"new"|"restore"|"page"|null>("new")
  const change:Change = useCallback((next,{replace,pager}={})=>{
    const hash = link(next)
    if (!replace && hash!==location.hash) {
      if (pager) {
        rememberPosition(positionOf(document.getElementById(pager)))
        focus.current = "page"
      }
      history.pushState({internal:true,pageStart:!!pager},"",hash)
    } else history.replaceState(history.state,"",hash)
    set(next)
  },[])
  useEffect(()=>{
    const visit = ()=>{
      // The page cannot take focus while a modal is open.
      close()
      focus.current = history.state?.scroll !== undefined ? "restore" : history.state?.pageStart ? "page" : "new"
      reset(n=>n+1)
      set(route(location.hash))
    }
    // Hash traversal also fires popstate. A second handler would erase restored focus.
    window.addEventListener("popstate",visit)
    return ()=>window.removeEventListener("popstate",visit)
  },[close])
  useLayoutEffect(()=>{
    document.title = titles[current.page]+" · IPO Intelligence"
    if (current.page!=="missing" && !current.error && location.hash!==link(current)) {
      history.replaceState(history.state,"",link(current))
    }
    if (!focus.current) return
    const action = focus.current
    focus.current = null
    const previous: Position | null = action==="restore" ? history.state : null
    const anchor = previous && openerAt(previous)
    // The previous page or row may have disappeared in a newer publication.
    if (action==="page" || (previous && !anchor)) {
      const first = document.querySelector<HTMLElement>("#list-page tbody a")
        ?? document.getElementById("search-all")
        ?? document.querySelector<HTMLElement>(readingControls)
        ?? document.getElementById("search")
      first?.focus({preventScroll:true})
      const block = first?.closest("table") ?? first
      block?.scrollIntoView({block:"start"})
      return
    }
    const target = anchor ?? document.getElementById(current.params.topic || "content")
    target?.focus({preventScroll:true})
    if (previous && anchor) {
      window.scrollTo(0,previous.scroll)
      // Reflow or a new publication may have moved the opener since departure.
      const rect = anchor.getBoundingClientRect()
      if (rect.top<0 || rect.bottom>innerHeight) anchor.scrollIntoView({block:"nearest"})
    } else if (current.params.topic) target?.scrollIntoView()
    else window.scrollTo(0,0)
  },[current])
  function navigate(e:MouseEvent) {
    const a = (e.target as Element).closest("a")
    if (!a || !a.hash.startsWith("#/") || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    const dialog = a.closest("dialog")
    rememberPosition(dialog && dialogOrigin ? dialogOrigin : positionOf(a))
    if (dialog) close()
    focus.current="new"
    reset(n=>n+1)
    change(route(a.hash))
  }
  return {current,change,entry,navigate}
}

function App() {
  const {phase,data,now,check} = useReader()
  const [panel,setPanel] = useState<{name:"menu"|"search",origin:Position}|null>(null)
  const ref = useRef<HTMLDialogElement>(null)
  const [query,setQuery] = useState("")
  const close = useCallback(()=>{ref.current?.close();setPanel(null);setQuery("")},[])
  const {current,change,entry,navigate} = useNavigation(close,panel?.origin)
  const {page,key} = current
  const view = useMemo(()=>data && context(data.doc,now),[data,now])
  const issue = key ? data?.lookup(key) : undefined
  const search = (e:MouseEvent<HTMLButtonElement>)=>setPanel({name:"search",origin:positionOf(e.currentTarget)})
  useEffect(()=>{
    function shortcut(e:KeyboardEvent) {
      if (e.key==="/" && !e.metaKey && !e.altKey && !e.ctrlKey && !(e.target as Element).closest("input,select") && !ref.current?.open) {
        e.preventDefault()
        // Capture focus before showModal moves it into the search field.
        setPanel({name:"search",origin:shortcutPosition()})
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
  const hits = panel?.name==="search" && data ? data.doc.issues.filter(i=>matches(i,query)) : []
  return <div onClick={navigate}>
    <a className="skip" href="#content" onClick={e=>{e.preventDefault();document.getElementById("content")?.focus()}}>Skip to content</a>
    <header>
      <div className="review"><div className="wrap spread">
        <div className="flex"><strong><Icon name="eye"/> Fictional preview</strong>
          {data ? <span className="clock">As of <Stamp at={data.doc.as_of}/></span> :
            phase==="checking" && <span className="clock">Awaiting data cutoff</span>}</div>
        <button id="check-updates" onClick={check} aria-disabled={phase==="checking"}>{phase==="checking"?"Checking…":phase==="unavailable"?"Retry":"Check for updates"}</button>
      </div></div>
      <div className="mast"><div className="nav wrap">
        <a className="logo" href="#/"><Mark/>IPO Intelligence</a>
        <nav aria-label="Primary" className="menu">{nav}</nav>
        <div className="flex">
          <button className="search" id="search" aria-label="Search IPOs" aria-keyshortcuts="/" aria-haspopup="dialog" onClick={search}>
            <Icon name="search"/><span>Search IPOs</span><kbd aria-hidden="true">/</kbd></button>
          <button id="menu" className="icon" aria-label="Open navigation" aria-haspopup="dialog" onClick={e=>setPanel({name:"menu",origin:positionOf(e.currentTarget)})}><Icon name="menu"/></button>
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
            <button id="search-all" className="control" onClick={search}>Search all IPOs</button><Action href="#/">Back to Home</Action></div> :
          !data ? <div className="panel empty"><h1>{phase==="checking"?"Loading publication…":"Publication unavailable"}</h1>
            {phase!=="checking" && <p>Use Retry to check again. Current offers cannot be confirmed.</p>}
            <Action href="#/methodology">Methodology</Action></div> :
          isList(page) ? <Lists key={entry} current={current} change={change} page={page}/> :
          issue ? <Detail key={issue.issue_id} i={issue} search={search}/> : <Home/>}
      </Context.Provider>
    </main>
    <footer className="wrap spread"><p className="sub">Indian mainboard IPOs · Fictional preview · All times in IST</p>
      <Action href="#/methodology">Methodology</Action></footer>
    <dialog ref={ref} aria-labelledby="popup" onCancel={close} onKeyDown={e=>{if(e.key==="Escape"){e.preventDefault();close()}}}>
      <div className="cap spread"><h2 id="popup">{panel?.name==="menu"?"Navigation":"Search all IPOs"}</h2>
        <button className="icon" aria-label="Close" onClick={close}><Icon name="close"/></button></div>
      {panel?.name==="menu" ? <nav aria-label="Mobile">{nav}</nav> : panel?.name==="search" && (data || phase==="checking" ? <>
        <div className="line"><label>Issuer name or ID<input type="search" maxLength={100} autoComplete="off" value={query}
          onChange={e=>setQuery(e.target.value)}/></label>
          <small role="status">{data ? hits.length+" matching IPOs" : "Loading publication…"}</small></div>
        {hits.map(i=><a className="choice" key={i.issue_id} href={issueLink(i.issue_id)}>{i.name}<small>{i.issue_id}</small></a>)}
      </> : <p className="line">Publication unavailable</p>)}
    </dialog>
  </div>
}
createRoot(document.getElementById("root")!).render(<App/>)
