import { type Accepted, verify } from "./bytes"
import { clock, instant } from "./time"

export type State = {
  data?: Accepted
  phase: "checking" | "ready" | "offline" | "unavailable"
}

export function reader(url: string, transport = fetch, now = clock) {
  let state: State = {phase:"checking"}
  const listeners = new Set<() => void>()
  let floor: bigint | null = null
  let running: AbortController | undefined

  function publish(update: State) {
    state = update
    listeners.forEach(fn => fn())
  }

  function conceal() {
    running?.abort()
    running = undefined
    publish({phase:"checking"})
  }

  async function check() {
    if (running) return
    const request = running = new AbortController()
    const active = state.data
    let received = false
    // Only total transport failure permits keeping an already accepted snapshot.
    function failure() {
      if (running !== request) return
      running = undefined
      publish(!received && active ? {phase:"offline", data:active} : {phase:"unavailable"})
    }
    const timer = setTimeout(() => {
      request.abort()
      failure()
    }, 10000)
    publish({phase:"checking", data:active})
    try {
      const res = await transport(url, {mode:"same-origin", cache:"no-store", credentials:"omit",
        redirect:"manual", referrerPolicy:"no-referrer", signal:request.signal,
        headers: active ? {"If-None-Match":active.tag} : {}})
      received = true
      if (running !== request) return
      const data = await verify(res, url, now, active)
      if (running !== request) return
      if ((data.activation ?? instant(data.doc.published_at)) > now() ||
          (data.activation !== null && floor !== null && data.activation < floor)) {
        throw Error("Invalid activation")
      }
      floor = data.activation ?? floor
      running = undefined
      publish({phase:"ready", data})
    } catch {
      failure()
    } finally {
      clearTimeout(timer)
    }
  }

  return {
    check, conceal, current: () => state,
    subscribe(fn: () => void) {
      listeners.add(fn)
      return () => { listeners.delete(fn) }
    },
  }
}
