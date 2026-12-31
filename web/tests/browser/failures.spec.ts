import {readFileSync,unlinkSync} from "node:fs"
import {check, expect, test} from "./fixture"

test("malformed publications are denied before conditional reuse, with no hidden data",async({page,site})=>{
  site.put("v1")
  await page.goto(site.url+"#/ipo/fictional%3A1")
  const main = page.locator("main")
  await expect(main).toContainText("Example IPO")
  await page.locator(".coverage summary").click()
  await expect(main).toContainText("Unverified in this format")
  await page.getByText("Sources and times").click()
  await expect(main).toContainText("Individual calendar receipt times unavailable")
  site.put("v2")
  await check(page)
  await expect(main).toContainText("Recorded 6 Apr 2026")
  await expect(main).not.toContainText("Unverified")
  const valid = readFileSync(site.file,"utf8")
  const bad = [
    valid.replace('"carried":false','"private":"SENTINEL","carried":false'),
    valid.replace('"schema_version":2','"schema_version":999'),
    valid.replace('"currency":','"currency":"INR","currency":'),
    valid.replace(/"activated_at":"[^"]+"/,'"activated_at":"2030-01-01T00:00:00Z"'),
    "{", Buffer.from([255]),
  ]
  for (const invalid of bad) {
    site.put(Buffer.from(invalid))
    await check(page,typeof invalid==="string" && invalid.includes("2030")?200:503)
    await expect(page.locator("h1")).toHaveText("Publication unavailable")
    expect(await page.content()).not.toMatch(/SENTINEL|Example IPO|Fictional exchange/)
    site.put("v2")
    await check(page)
    await expect(main).toContainText("Example IPO")
  }
  unlinkSync(site.file)
  await check(page,503)
  await page.locator("main").getByText("Methodology").click()
  await expect(page.locator("main")).toContainText("NSE is the benchmark")
  await page.goBack()
  await expect(page.locator("body")).not.toContainText("Example IPO")
})

test("trusted snapshot survives offline only, cold error has recovery and no fake count",async({page,site})=>{
  const target = site.url+"current.json"
  await page.route(target,r=>r.abort("internetdisconnected"))
  await page.goto(site.url)
  await expect(page.locator("h1")).toHaveText("Publication unavailable")
  await expect(page.locator(".count")).toHaveCount(0)
  await page.unroute(target)
  await check(page)
  await expect(page.locator("h1")).toContainText("Open mainboard IPOs")
  await page.route(target,r=>r.abort("internetdisconnected"))
  await page.getByText("Check for updates").click()
  await expect(page.locator("aside")).toContainText("Offline")
  await expect(page.locator("main")).toContainText("Aruna Grid Systems")
  await page.unroute(target)
  for (const status of [403,404,503,304,200,302]) {
    await page.route(target,r=>r.fulfill({status,contentType:"application/json",
      headers:{ETag:'"'+"f".repeat(64)+'"',...(status===302?{Location:"/index.html"}:{})},
      body:status===200?readFileSync(site.file):""}),{times:1})
    await page.getByText("Check for updates").click()
    await expect(page.locator("h1")).toHaveText("Publication unavailable")
    expect(await page.content()).not.toContain("Aruna Grid Systems")
    await check(page)
    await expect(page.locator("main")).toContainText("Aruna Grid Systems")
  }
})

test("visibility and persisted page restoration check rights before restoring content",async({page,site})=>{
  await page.goto(site.url+"#/ipo/fictional%3A20")
  await expect(page.locator("h1")).toHaveText("Pavan Solar Systems")
  const reads = ()=>site.reads.filter(s=>s==="current.json").length
  const visible = (hidden:boolean)=>page.evaluate(hidden=>{
    Object.defineProperty(document,"hidden",{value:hidden,configurable:true})
    document.dispatchEvent(new Event("visibilitychange"))
  },hidden)
  await visible(true)
  await page.clock.setFixedTime(new Date("2026-04-10T11:29:59+05:30"))
  await visible(false)
  await visible(true)
  await page.clock.setFixedTime(new Date("2026-04-10T11:59:59+05:30"))
  await visible(false)
  await expect.poll(reads).toBe(2)
  await page.evaluate(()=>window.dispatchEvent(new PageTransitionEvent("pagehide",{persisted:true})))
  expect(await page.content()).not.toContain("Pavan Solar Systems")
  unlinkSync(site.file)
  await page.evaluate(()=>window.dispatchEvent(new PageTransitionEvent("pageshow",{persisted:true})))
  await expect(page.locator("h1")).toHaveText("Publication unavailable")
  expect(reads()).toBe(3)
})

test("clock-only boundaries never poll, keep cutoff membership and age old dates",async({page,site})=>{
  await page.clock.install({time:new Date("2026-04-10T11:00:00+05:30")})
  await page.clock.pauseAt(new Date("2026-04-10T11:00:02+05:30"))
  await page.goto(site.url+"#/open")
  const main = page.locator("main")
  await expect(main).toContainText("Carried · Stale")
  await page.clock.fastForward(6*3600*1000)
  await expect(main).not.toContainText("Stale")
  await expect(main).toContainText("Last reported")
  await page.clock.fastForward(7*3600*1000)
  await expect(page.locator("h1")).toContainText("as of 10 Apr 2026")
  await expect(main).not.toContainText("Closing today")
  await expect(main).toContainText("Scheduled close 10 Apr 2026")
  await expect(main).not.toContainText("Calendar overdue")
  await page.clock.fastForward(7.5*3600*1000)
  await expect(main).toContainText("Calendar overdue")
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(1)
})

test("malformed and unknown links stay local and text cannot create markup",async({page,site})=>{
  for(const path of ["ipo/fictional%3A999","ipo/fictional%253A1","%","https://invalid","open?q=%EF%FF"]) {
    await page.goto(site.url+"#/"+path)
    await expect(page.locator("h1")).toHaveText("Page unavailable")
  }
  await page.goto(site.url+"#/open?q=%3Cimg%20src%3Dx%3E")
  await expect(page.getByRole("searchbox")).toHaveValue("<img src=x>")
  expect(site.reads.every(p=>/^(|current\.json|assets\/index-[\w-]+\.(js|css))$/.test(p))).toBe(true)
})

test("late response, timeout during issuer change and recovery do not mix snapshots",async({page,site})=>{
  await page.clock.install({time:new Date("2026-04-10T11:00:00+05:30")})
  await page.clock.pauseAt(new Date("2026-04-10T11:00:02+05:30"))
  await page.goto(site.url+"#/ipo/fictional%3A1")
  await expect(page.locator("h1")).toHaveText("Aruna Grid Systems")
  const gate = Promise.withResolvers<void>()
  const arrived = Promise.withResolvers<void>()
  await page.route(site.url+"current.json",async route=>{
    arrived.resolve()
    await gate.promise
    await route.fulfill({status:503})
  },{times:1})
  await page.getByText("Check for updates").click()
  await arrived.promise
  await page.getByText("Change IPO").click()
  await page.getByRole("dialog").getByText("Pavan Solar Systems").click()
  await expect(page.locator("h1")).toHaveText("Pavan Solar Systems")
  await expect(page.locator("body")).not.toContainText("Aruna Grid Systems")
  await expect(page.locator("main")).toBeFocused()
  await page.clock.fastForward(10000)
  await expect(page.locator("aside")).toContainText("Offline")
  site.put("corrected")
  await check(page)
  gate.resolve()
  await expect(page.locator(".calculation")).toContainText("+₹23.00")
  await expect(page.getByText("Check for updates")).toBeFocused()
  await expect(page.locator("aside")).toHaveCount(0)
})
