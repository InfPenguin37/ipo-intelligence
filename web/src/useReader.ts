import { useEffect, useState, useSyncExternalStore } from "react"
import { flushSync } from "react-dom"
import { reader } from "./reader"
import { clock } from "./time"
import { nextChange } from "./freshness"

const source = reader(new URL("/current.json", location.origin).href)

export function useReader() {
  const state = useSyncExternalStore(source.subscribe, source.current)
  const [now, setTime] = useState(clock)
  useEffect(() => {
    let hidden: number | undefined
    function visible() {
      if (document.hidden) {
        hidden ??= Date.now()
        return
      }
      setTime(clock())
      if (hidden !== undefined && Date.now() - hidden >= 30 * 60_000) void source.check()
      hidden = undefined
    }
    function hide(e: PageTransitionEvent) {
      if (e.persisted) {
        hidden = undefined
        flushSync(source.conceal)
      }
    }
    function restore(e: PageTransitionEvent) {
      if (e.persisted) {
        hidden = undefined
        setTime(clock())
        void source.check()
      }
    }
    void source.check()
    document.addEventListener("visibilitychange", visible)
    window.addEventListener("pagehide", hide)
    window.addEventListener("pageshow", restore)
    return () => {
      document.removeEventListener("visibilitychange", visible)
      window.removeEventListener("pagehide", hide)
      window.removeEventListener("pageshow", restore)
    }
  }, [])
  useEffect(() => {
    if (!state.data) return
    const at = clock()
    if (at - now > 1000000n) setTime(at)
    const timer = setTimeout(() => setTime(clock()), nextChange(state.data.doc, at))
    return () => clearTimeout(timer)
  }, [state.data, now])
  return {...state, now, check:source.check}
}
