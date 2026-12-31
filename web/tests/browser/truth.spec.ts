import {publication} from "../scenarios"
import {check, expect, test} from "./fixture"

// Deliberately literal display answers. Never import a production formatter or selector here.
const examples = [
  ["busy",20,["NSE",98,120,22,22/98*100],"₹120.00 − ₹98.00 = +₹22.00","+22.45%"],
  ["corrected",20,["NSE",98,121,23,23/98*100],"₹121.00 − ₹98.00 = +₹23.00","+23.47%"],
  ["busy",21,["BSE",100,94,-6,-6],"₹94.00 − ₹100.00 = −₹6.00","−6.00%"],
  ["busy",22,["NSE",100,100,0,0],"₹100.00 − ₹100.00 = ₹0.00","Flat per share"],
  ["busy",23,["NSE",0,10,10,null],"₹10.00 − ₹0.00 = +₹10.00","Percentage undefined"],
  ["nse",20,["NSE",5,-1,-6,-120],"−₹1.00 − ₹5.00 = −₹6.00","−120.00%"],
  ["fractional",20,["NSE",98,98.004,98.004-98,(98.004-98)/98*100],"₹98.004 − ₹98.00 = +₹0.004","+0.00408%"],
] as const
for (const [mode,id,prices,formula,description] of examples) {
  test("C1 independent opening result "+mode+" "+id, async ({page,site})=>{
    const {bytes,truth} = publication(mode)
    const key = "fictional:"+id
    expect(truth.prices[key]).toEqual(prices)
    site.put(bytes)
    await page.goto(site.url+"#/ipo/"+encodeURIComponent(key))
    await expect(page.getByRole("heading",{level:1})).toHaveAccessibleName(truth.names[key])
    await expect(page.getByRole("heading",{name:prices[0]+" opening result"})).toBeVisible()
    await expect(page.locator(".formula")).toHaveText(formula)
    await expect(page.locator(".calculation")).toContainText(description)
    if(mode==="nse") await expect(page.locator(".milestones")).not.toContainText("Final close")
  })
}

test("C1 global denominator, pending scope and exchange reasons", async ({page,site})=>{
  const {truth,bytes} = publication("summary")
  expect(truth.results).toMatchObject({verified:4,positive:2,negative:1,flat:1,pending:2,
    percentage_count:3,mean_pct:5.482993197278912,median_pct:0})
  site.put(bytes)
  await page.goto(site.url+"#/results?outcome=loss")
  await expect(page.locator(".totals dd")).toHaveText(["4","2","2","1","1","+5.48%","0.00%"])
  await expect(page.locator("tbody tr")).toHaveCount(1)
  await expect(page.locator("tbody")).toContainText("Tara Alloy Works")
  await page.getByRole("combobox",{name:"Outcome",exact:true}).selectOption("pending")
  await expect(page.locator("tbody tr")).toHaveCount(2)
  await expect(page.locator("tbody")).not.toContainText("Neelora")
  site.put("busy")
  await check(page)
  await expect(page.locator("tbody tr")).toHaveCount(3)
  for (const [name,reason] of [["Summit Mills","Awaiting NSE opening price"],["Dune Paper","Awaiting final issue price"],
    ["Sandstone","Exchange not confirmed"]] as const) {
    const row = page.getByRole("row").filter({hasText:name})
    await expect(row).toContainText(reason)
    await expect(row).not.toContainText("₹0.00")
  }
})

test("C1 + J09 equal observations, omitted retail, retry, new value, withdrawal",async({page,site})=>{
  site.put("earlier")
  await page.goto(site.url+"#/ipo/fictional%3A6")
  const panel=page.locator("section").filter({hasText:"Subscription demand"})
  await expect(panel).toContainText("12.00×")
  for(const [mode,code,value] of [["busy",200,"0.00×"],["busy",304,"0.00×"],["returned",200,"12.00×"],
    ["withheld",200,"Not available for publication"]] as const){
    site.put(mode)
    await check(page,code)
    await expect(panel).toContainText(value)
    await expect(panel).toContainText("5.00×")
    await expect(panel).toContainText("Carried · Stale")
    await expect(panel).toContainText("−1.00×")
    await expect(panel.locator("time").first()).toHaveAttribute("datetime","2026-04-10T10:00:00+05:30")
    if(mode==="busy") await expect(panel.locator('time[datetime="2026-04-10T10:30:00+05:30"]')).toHaveCount(2)
    if(mode==="returned") await expect(panel).toContainText("10:55 IST")
  }
  expect(await page.content()).not.toMatch(/12\.00×|0\.00×/)
  const f=page.locator("section").filter({hasText:"Financials"})
  for(const term of ["Incomplete financial statement","FY2026","−₹3.50 crore","FY2025","Unit unknown","Basis unknown"])
    await expect(f).toContainText(term)
  expect(site.reads.filter(p=>p==="current.json")).toHaveLength(5)
})

test("C1 + J10 inspector age, unknown open, combined milestones and gaps",async({page,site})=>{
  for (const [time,stale] of [["10:44:59",false],["10:45:00",true],["17:00:00",false]] as const) {
    const at="2026-04-10T"+time+"+05:30"
    const {bytes,inspector}=publication("threshold",at)
    expect(inspector.stale_subscription_fields["fictional:6"]?.includes("sub_retail")??false).toBe(stale)
    await page.clock.setFixedTime(new Date(at))
    if(time==="10:44:59"){ site.put(bytes); await page.goto(site.url+"#/open") }
    else await check(page,304)
    const row=page.getByRole("row").filter({hasText:"Aakar Ceramics"})
    await expect(row).toContainText(stale?"Carried · Stale":"Carried")
    if(!stale) await expect(row).not.toContainText("Stale")
    await expect(row).toContainText("10:00 IST")
  }
  await page.getByRole("link",{name:"Meridian Fibreworks"}).click()
  await expect(page.locator("main")).toContainText("Session timing unknown")
  await page.goto(site.url+"#/ipo/fictional%3A20")
  const events=page.locator(".milestones")
  await expect(events.locator("tbody tr")).toHaveCount(3)
  await expect(events).toContainText("Daily close · Final close")
  await expect(events).not.toContainText("7 Apr 2026")
  await events.locator("summary").last().click()
  await expect(events).toContainText("Recorded 10 Apr 2026, 10:30 IST")
})
