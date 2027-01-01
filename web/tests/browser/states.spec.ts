import {expect,test} from "./fixture"
import {reference} from "../scenarios"

test("C3 narrow and wide state gallery",async({site,page},info)=>{
  const main=page.locator("main")
  async function capture(name:string){
    await page.evaluate(()=>new Promise<void>(resolve=>requestAnimationFrame(()=>requestAnimationFrame(()=>resolve()))))
    expect(await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth),name).toBe(0)
    await page.screenshot({path:info.outputPath(name+".png")})
  }
  await page.setViewportSize({width:390,height:844})
  const hold=Promise.withResolvers<void>()
  await page.route(site.url+"current.json",async r=>{await hold.promise;await r.continue()},{times:1})
  await page.goto(site.url)
  await expect(main).toContainText("Loading publication")
  const start=await page.locator(".mast").boundingBox()
  const footer=await page.locator("footer").boundingBox()
  try{ await capture("loading") }finally{ hold.resolve() }
  await expect(main).toContainText("Open mainboard")
  expect(footer!.y).toBeGreaterThanOrEqual(844)
  expect(await page.locator(".mast").boundingBox()).toEqual(start)
  for(const [mode,path,term,width] of [
    ["empty","","No open IPOs",390],["long","ipo/fictional%3A1","Fictionalxxx",320],
    ["large","open","₹12,34,567.89 crore",1440],["busy","ipo/fictional%3A21","−₹6.00",390],
    ["pending","ipo/fictional%3A20","Awaiting NSE",390],["stale","","Older publication",390],
    ["withheld","ipo/fictional%3A6","Not available for publication",320],
    ["missing","ipo/fictional%3A6","Not reported",390],
    ["unavailable","","Publication unavailable",390],["invalid","ipo/unknown","Page unavailable",390],
  ] as const) {
    await page.setViewportSize({width,height:width===1440?900:844})
    await page.clock.setFixedTime(new Date(mode==="stale"?"2026-04-14T10:30:00+05:30":reference))
    site.put(mode==="unavailable"?Buffer.from("{"):["stale","invalid","missing"].includes(mode)?"busy":mode)
    await page.goto(site.url+"#/"+path)
    await page.reload()
    await expect(main).toContainText(term)
    await expect(page.locator(".review button")).toHaveText(/Retry|Check for updates/)
    if(mode==="stale") expect(await page.locator("tbody .close-cell").first().innerText()).toBe("Scheduled close 10 Apr 2026")
    if(mode==="withheld"||mode==="missing") await page.getByText("Subscription demand",{exact:true}).scrollIntoViewIfNeeded()
    await capture(mode)
  }
})
