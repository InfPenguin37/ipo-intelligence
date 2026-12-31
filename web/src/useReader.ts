import { useEffect, useLayoutEffect, useState, useSyncExternalStore } from "react"
import { flushSync } from "react-dom"
import { reader } from "./reader"
import { clock } from "./time"
import { nextChange } from "./freshness"

const source = reader(new URL("/current.json", location.origin).href)

export function useReader() {
  const state = useSyncExternalStore(source.subscribe, source.current)
  const [now, setTime] = useState(clock)
  useEffect(() => {
    // A background tab can start (or resume) hidden without an initial event.
    let hidden = document.hidden ? Date.now() : undefined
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
        hidden = document.hidden ? Date.now() : undefined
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
  // A 304 reuses the document but completes a new read. Sample before paint
  // even when a short request straddled a calendar or session boundary.
  useLayoutEffect(() => {
    if (state.data) setTime(clock())
  }, [state])

  useEffect(() => {
    if (!state.data) return
    // Schedule from the same instant used by the rendered labels. If the
    // boundary passed during rendering, catch up on the next turn.
    const delay = nextChange(state.data.doc, now)
    const elapsed = Number((clock() - now) / 1000n)
    const timer = setTimeout(() => setTime(clock()), Math.max(0, delay - elapsed))
    return () => clearTimeout(timer)
  }, [state.data, now])
  return {...state, now, check:source.check}
}
