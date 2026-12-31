import {it, expect} from "vitest"
import {scenario} from "../scenarios"
import {link, route, paginate, group, select, matches} from "../../src/navigation"

const {doc} = scenario().snapshot
it("restricts fragments, IDs and parameters", () => {
  for (const hash of ["#/%", "#/ipo/fictional%253A1", "#/ipo/x", "#//host", "#/results?q=%zz"]) {
    expect(route(hash).page).toBe("missing")
  }
  expect(link(route("#/ipo/fictional:1"))).toBe("#/ipo/fictional%3A1")
  expect(link(route("#/open?dir=asc&sort=priority&q=a&q=b&topic=test&closing=today"))).toBe("#/open?closing=today")
  expect(link(route("#/results?outcome=loss&sort=date&dir=desc&page=2"))).toBe("#/results?page=2&outcome=loss")
  expect(route("#/upcoming?minCr=50&maxCr=0").error).toBeTruthy()
  expect(route("#/results?from=2026-04-31").error).toBeTruthy()
  expect(route("#/results?from=2026-04-10&to=2026-04-01").error).toBeTruthy()
  expect(route("#/results?q=" + "a".repeat(140)).params.q).toHaveLength(100)
  expect(route("#/methodology?topic=freshness").params.topic).toBe("freshness")
})
it("groups dated and exceptional offers separately and excludes due rows", () => {
  expect(select(doc,"open")).toHaveLength(6)
  expect(select(doc,"open",{closing:"today"})).toHaveLength(2)
  expect(select(doc,"open",{minCr:"430",maxCr:"430"})[0]?.name).toContain("Meridian")
  const soon = select(doc,"upcoming")
  expect(soon.map(i=>group(i,"2026-04-10")).sort()).toEqual(
    ["awaiting","closed","dated","dated","dated","dated","paused","paused","withdrawn"])
  expect(select(doc,"upcoming",{q:" SOla    IRRIGation "})).toHaveLength(2)
  expect(matches(soon[0]!, "fictional:")).toBe(false)
  expect(select(doc,"open",{q:"FICTIONAL:1"})).toHaveLength(1)
})
it("matches Python summary and uses inclusive dates, null last and stable tie order", () => {
  const r = doc.results
  for (const [outcome,n] of Object.entries({gain:r.positive,loss:r.negative,flat:r.flat,verified:r.verified,pending:r.pending})) {
    expect(select(doc,"results",{outcome})).toHaveLength(n)
  }
  expect(select(doc,"results",{from:"2026-04-10",to:"2026-04-10",outcome:"verified"})[0]?.visible).toBe(false)
  for (const dir of ["asc","desc"]) {
    const rows = select(doc,"results",{sort:"pct",dir})
    expect(rows.at(-1)?.outcome.listing_open_gain_pct).toBeNull()
    const flat = rows.filter(i=>i.outcome.listing_open_gain_pct===0).map(i=>i.issue_id)
    expect(flat).toEqual([...flat].sort())
    expect(paginate(rows).shown).toHaveLength(20)
    expect(paginate(rows,"999").shown).toHaveLength(8)
    expect(select(doc,"open",{sort:"overall",dir}).at(-1)?.subscriptions.sub_overall.value).toBeNull()
  }
})
