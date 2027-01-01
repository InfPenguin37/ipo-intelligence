import {unlinkSync} from "node:fs"
import {publication} from "../scenarios"
import {check, expect, test} from "./fixture"

test("J01 Back to closing offers, empty market, then partial recovery",async({page,site})=>{
  await page.setViewportSize({width:390,height:844})
  await page.goto(site.url)
  const offer=page.getByRole("link",{name:"Prism Harbour Logistics"})
  await offer.focus()
  const y=await page.evaluate(()=>scrollY)
  await page.keyboard.press("Enter")
  await expect(page.locator("h1")).toHaveText("Prism Harbour Logistics")
  await page.goBack()
  await expect(offer).toBeFocused()
  expect(await page.evaluate(()=>scrollY)).toEqual(y)
  site.put("empty")
  await check(page)
  await expect(page.locator("main")).toContainText("No open IPOs in this calendar")
  site.put("partial")
  await check(page)
  await expect(page.locator(".notice")).toContainText("Partial calendar")
  await expect(offer).toBeVisible()
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(3)
})

test("J02 same bookmark after amendment, namesake and schedule groups",async({page,site})=>{
  await page.goto(site.url+"#/upcoming")
  for(const t of ["Awaiting dates","Postponed","Suspended","Withdrawn","Bidding closed"])
    await expect(page.locator("main")).toContainText(t)
  await page.getByRole("link",{name:"Neelora Mobility"}).click()
  const bookmark=page.url()
  await expect(page.locator(".facts").first()).toContainText("13 Apr 2026")
  site.put("moved")
  await check(page)
  await expect(page).toHaveURL(bookmark)
  await expect(page.locator("h1")).toHaveText("Neelora Mobility India")
  await expect(page.locator(".facts").first()).toContainText("16 Apr 2026")
  await page.goBack()
  await expect(page.getByRole("link",{name:/Neelora Mobility India/})).toHaveCount(2)
  await expect(page.locator('[id="row-fictional:7"]')).toBeFocused()
  await page.getByRole("link",{name:/Neelora Mobility India.*fictional:8/}).click()
  await expect(page.locator(".facts").first()).toContainText("14 Apr 2026")
  await page.goto(bookmark)
  await expect(page.locator(".facts").first()).toContainText("fictional:7")
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(2)
})

test("J03 invalid range, ties and nulls on second page, then clamp",async({page,site})=>{
  await page.goto(site.url+"#/results?sort=pct")
  const rows=page.locator("tbody tr")
  await expect(rows).toHaveCount(20)
  const flat=await rows.filter({hasText:"Flat"}).locator("a").evaluateAll(as=>as.map(a=>a.id))
  expect(flat.length).toBeGreaterThan(1)
  expect(flat).toEqual([...flat].sort())
  await page.getByLabel("Listed from").fill("2026-03-01")
  await page.getByLabel("Listed to").fill("2026-02-28")
  await expect(page.getByRole("alert")).toContainText("earliest date first")
  await expect(rows).toHaveCount(20)
  await page.getByLabel("Listed to").fill("2026-04-10")
  await page.getByRole("button",{name:"Next"}).click()
  await expect(rows).toHaveCount(8)
  await expect(rows.last()).toContainText("Unavailable")
  site.put("summary")
  await check(page)
  await expect(rows).toHaveCount(6)
  await expect(page).not.toHaveURL(/page=2/)
  await expect(page.locator(".totals dd").first()).toHaveText("4")
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(2)
})

test("J04 J05 timeout, stale arrival, midnight and corrected issuer",async({page,site})=>{
  await page.clock.install({time:new Date("2026-04-10T23:59:30+05:30")})
  await page.clock.pauseAt(new Date("2026-04-10T23:59:45+05:30"))
  await page.goto(site.url+"#/ipo/fictional%3A1")
  await expect(page.locator("h1")).toHaveText("Aruna Grid Systems")
  const arrived=Promise.withResolvers<void>(), release=Promise.withResolvers<void>(), done=Promise.withResolvers<void>()
  await page.route(site.url+"current.json",async route=>{
    const response=await route.fetch()
    arrived.resolve()
    await release.promise
    try { await route.fulfill({response}) } finally { done.resolve() }
  },{times:1})
  await page.getByText("Check for updates").click()
  await arrived.promise
  await page.getByText("Change IPO").click()
  await page.locator("dialog").getByText("Pavan Solar Systems").click()
  await expect(page.locator(".formula")).toContainText("+₹22.00")
  await page.clock.fastForward(10000)
  await expect(page.locator("aside")).toContainText("Offline")
  await page.clock.fastForward(5000)
  await expect(page.locator("main")).toContainText("Older publication")
  await expect(page.locator("main")).toContainText("Offline")
  await expect(page.locator("main")).not.toContainText("Closing today")
  site.put("corrected")
  await check(page)
  release.resolve()
  await done.promise
  await expect(page.locator(".formula")).toContainText("+₹23.00")
  await expect(page.locator("main")).not.toContainText(/Aruna|Offline|\+₹22/)
  await page.locator(".coverage summary").click()
  await expect(page.locator(".coverage")).toContainText("10:59 IST")
  await page.getByRole("link",{name:"Listing results",exact:true}).click()
  await expect(page.locator("tbody")).toContainText("+₹23.00")
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(2) // plus the intercepted request
})

test("J06 cold offline, missing file, withdrawal, Back and narrower recovery",async({page,site})=>{
  await page.route(site.url+"current.json",r=>r.abort("internetdisconnected"),{times:1})
  await page.goto(site.url+"#/ipo/fictional%3A6")
  await expect(page.locator("h1")).toHaveText("Publication unavailable")
  unlinkSync(site.file)
  await check(page,503)
  await expect(page.locator(".count")).toHaveCount(0)
  site.put("earlier")
  await check(page)
  await page.getByText("Sources and times").click()
  await expect(page.locator("main")).toContainText("12.00×")
  await page.getByRole("link",{name:"Home",exact:true}).click()
  unlinkSync(site.file)
  await check(page,503)
  await page.goBack()
  await expect(page.locator("h1")).toHaveText("Publication unavailable")
  expect(await page.content()).not.toMatch(/Aakar Ceramics|12\.00×|Fictional exchange/)
  site.put("withheld")
  await check(page)
  await expect(page.locator("main")).toContainText("Not available for publication")
  expect(await page.content()).not.toContain("12.00×")
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(4)
})

test("J07 mismatched 304 clears the conditional tag before reactivation",async({page,site})=>{
  const url=site.url+"current.json"
  const tags:(string|undefined)[]=[]
  page.on("request",r=>{if(r.url()===url) tags.push(r.headers()["if-none-match"])})
  await page.goto(site.url)
  await expect(page.locator("h1")).toContainText("Open mainboard")
  await check(page,304)
  await page.route(url,r=>r.fulfill({status:304,headers:{ETag:'"'+ "b".repeat(64)+'"'}}),{times:1})
  await check(page,304)
  await expect(page.locator("h1")).toHaveText("Publication unavailable")
  const replacement=publication("reactivated")
  expect(replacement.inspector.revision_id).toBe(publication().inspector.revision_id)
  site.put(replacement.bytes)
  await check(page)
  await page.locator(".coverage summary").click()
  await expect(page.locator(".coverage")).toContainText("10:59 IST")
  expect(tags[1]).toMatch(/^"[0-9a-f]{64}"$/)
  expect(tags).toEqual([undefined,tags[1],tags[1],undefined])
})

test("J08 dual pending to verified and amended, pending again and deliberate rollback",async({page,site})=>{
  site.put("dual-pending")
  await page.goto(site.url+"#/ipo/fictional%3A20")
  const main=page.locator("main")
  await expect(main).toContainText("Awaiting NSE opening price")
  for(const [mode,text] of [["busy","+₹22.00"],["corrected","+₹23.00"],["pending","Awaiting NSE opening price"],
    ["rollback","+₹22.00"]] as const){
    site.put(mode)
    await check(page)
    await expect(main).toContainText(text)
    await expect(main.locator(".formula")).toHaveCount(mode==="pending"?0:1)
    if(mode!=="corrected") await expect(main).not.toContainText("+₹23.00")
  }
  await page.locator(".coverage summary").click()
  await expect(page.locator(".coverage")).toContainText("10:54 IST")
  await expect(page.locator(".coverage")).toContainText("11:00 IST")
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(5)
})

test("J11 conditional invalid disclosure is denied before response bytes",async({page,site})=>{
  const valid=publication().bytes.toString()
  await page.goto(site.url)
  await expect(page.locator("h1")).toContainText("Open mainboard")
  const bad=[
    valid.replace('"schema_version":2','"schema_version":3'),
    valid.replace('"carried":false','"private":"C5_SENTINEL","carried":false'),
    valid.replace('"currency":','"currency":"INR","currency":'),
    valid.replace('"currency":','"next_refresh_at":"bad","currency":'),
    valid.replace('"Fictional issuer"','"C5_RESTRICTED"'),
    "{",Buffer.from([255]),
  ]
  for(const sample of bad){
    site.put(Buffer.from(sample))
    const wait=page.waitForResponse(r=>r.url().endsWith("current.json"))
    await check(page,503)
    const r=await wait
    expect(r.request().headers()["if-none-match"]).toBeTruthy()
    expect(r.headers().etag).toBeUndefined()
    expect(await r.body()).toHaveLength(0)
    expect(await page.content()).not.toMatch(/C5_SENTINEL|C5_RESTRICTED|Aruna Grid/)
    site.put("busy")
    await check(page)
    await expect(page.locator("h1")).toContainText("Open mainboard")
  }
})

test("J12 fragment isolation, deep re-entry and refused paths",async({page,site})=>{
  await page.goto(site.url+"#/ipo/fictional%3A20")
  await expect(page.locator(".formula")).toContainText("+₹22")
  await page.reload()
  await expect(page.locator("h1")).toHaveText("Pavan Solar Systems")
  await page.goto(site.url+"#/ipo/wrong")
  await expect(page.locator("h1")).toHaveText("Page unavailable")
  await page.goto(site.url+"#/results?q=%3Cb%3Ex%3C%2Fb%3E")
  await expect(page.getByRole("searchbox")).toHaveValue("<b>x</b>")
  await expect(page.locator("tbody tr")).toHaveCount(0)
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(2)
  for(const [path,method,code] of [["private/current-meta.json","GET",404],["%2e%2e%2fprivate","GET",404],
    ["editor","POST",405],["current.json","POST",405]] as const) {
    const r=await page.request.fetch(site.url+path,{method,maxRedirects:0})
    expect(r.status()).toBe(code)
    expect(await r.body()).toHaveLength(0)
    expect(r.headers()["cache-control"]).toBe("no-store")
    expect(r.headers()["content-security-policy"]).toContain("connect-src 'self'")
  }
  await check(page,304)
})

for(const zone of ["America/Los_Angeles","Asia/Kolkata"]){
  test.describe(zone,()=>{
    test.use({timezoneId:zone})
    test("J13 New Year preserves due population through grace",async({page,site})=>{
      site.put("year-end")
      for(const [at,old,overdue] of [["2026-12-31T23:59:59",false,false],["2027-01-01T00:00:00",true,false],
        ["2027-01-01T07:29:59",true,false],["2027-01-01T07:30:00",true,true]] as const) {
        const t=at+"+05:30"
        const {inspector}=publication("year-end",t)
        expect(inspector.calendar_overdue).toBe(overdue)
        await page.clock.setFixedTime(new Date(t))
        if(!old) await page.goto(site.url+"#/results")
        else await check(page,304)
        await expect(page.locator(".totals dd").nth(1)).toHaveText("1")
        await expect(page.locator("tbody tr")).toHaveCount(2)
        await expect(page.locator("tbody")).toContainText("31 Dec 2026")
        await expect(page.getByText(/Older publication/)).toHaveCount(Number(old))
        await expect(page.getByText(/Calendar overdue/)).toHaveCount(Number(overdue))
      }
      expect(site.reads.filter(s=>s==="current.json")).toHaveLength(4)
    })
  })
}
