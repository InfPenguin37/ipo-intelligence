import {chromium, type Page, type Locator} from "@playwright/test"
import {mkdirSync,mkdtempSync,writeFileSync,rmSync} from "node:fs"
import {tmpdir} from "node:os"
import {join} from "node:path"
import {expect,test} from "./fixture"
import {reference} from "../scenarios"

// Use Chrome's native per-profile zoom. Resizing a viewport alone cannot exercise it.
test("C3 real 200% page zoom with a disposable Chrome profile",async({site},info)=>{
  const root=mkdtempSync(join(tmpdir(),"zoom-"))
  mkdirSync(join(root,"Default"))
  writeFileSync(join(root,"Default","Preferences"),JSON.stringify({
    partition:{default_zoom_level:{x:Math.log(2)/Math.log(1.2)}},
  }))
  const context=await chromium.launchPersistentContext(root,{
    executablePath:process.env.CHROME_PATH ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    args:["--window-size=1280,900","--disable-background-networking","--disable-component-update",
      "--disable-sync","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"],
    viewport:null,serviceWorkers:"block",
  })
  try {
    await context.route("**/*",r=>r.request().url().startsWith(site.url)?r.continue():r.abort())
    const p=context.pages()[0]!
    await p.clock.setFixedTime(new Date(reference))
    for(const path of ["","open","upcoming","ipo/fictional%3A1","ipo/fictional%3A20","results","methodology"]){
      await p.goto(site.url+"#/"+path)
      await expect(p.getByText("Check for updates")).toBeVisible()
      await expect(p.locator("h1")).toHaveCount(1)
      expect(await p.evaluate(()=>[outerWidth,innerWidth,devicePixelRatio,visualViewport?.scale,
        document.documentElement.scrollWidth])).toEqual([1280,640,2,1,640])
      if(path==="results") {
        const cdp=await context.newCDPSession(p)
        const {data}=await cdp.send("Page.captureScreenshot")
        writeFileSync(info.outputPath("zoom.png"),Buffer.from(data,"base64"))
      }
    }
  } finally {
    await context.close()
    rmSync(root,{recursive:true,force:true})
  }
})

async function tabTo(page:Page,goal:Locator) {
  await expect(goal).toBeVisible()
  for(let i=0;i<75;i++){
    if(await goal.evaluate(el=>el===document.activeElement)){
      await expect(goal).toBeInViewport()
      await expect(goal).toHaveCSS("outline-style","solid")
      return
    }
    await page.keyboard.press("Tab")
  }
  throw Error("Not reachable by Tab: "+goal)
}

test("J15 keyboard at 320px reaches zero, loss, source, unavailable panels and retry",async({page,site})=>{
  await page.setViewportSize({width:320,height:568})
  await page.emulateMedia({reducedMotion:"reduce"})
  await page.goto(site.url)
  await expect(page.locator(".tag.amber")).toHaveCount(2)
  const enter=async (el:Locator)=>{await tabTo(page,el);await page.keyboard.press("Enter")}
  const link=(name:string)=>page.getByRole("link",{name,exact:true})
  const retry=page.locator(".review button")
  const main=page.locator("main")
  await enter(page.locator(".skip"))
  await expect(main).toBeFocused()
  await enter(link("Aruna Grid Systems"))
  await enter(page.getByText("Sources and times"))
  await expect(page.locator("details.rule")).toHaveAttribute("open","")
  await expect(main).toContainText("8.42×")
  await page.keyboard.press("/")
  await expect(page.getByRole("searchbox")).toBeFocused()
  await page.keyboard.type("Aakar")
  await enter(page.locator(".choice"))
  await expect(main).toContainText("0.00×")
  await expect(main).toContainText("−1.00×")
  await expect(main).toContainText("Carried · Stale")
  await expect(main).toContainText("−₹3.50 crore")
  await expect(main).toContainText("Listing gain forecast")
  await expect(main).toContainText("Forecasts are paused")
  await enter(page.getByRole("button",{name:"Open navigation"}))
  await enter(page.getByRole("dialog").getByText("Listing results"))
  await expect(page.locator("caption")).toContainText("Listing history")
  const filter=page.getByRole("combobox",{name:"Outcome"})
  await tabTo(page,filter)
  await page.keyboard.press("f")
  await page.keyboard.press("Enter")
  await expect(filter).toHaveValue("flat")
  await expect(page.locator("tbody tr").first()).toContainText("0.00%")
  await expect(main).toContainText("Forecast accuracy")
  await expect(main).toContainText("No forecasts are published")
  await enter(link("About forecasts"))
  await expect(page.locator("#forecasts")).toBeFocused()
  expect(await page.evaluate(()=>document.getAnimations().length)).toBe(0)
  await enter(link("Back to Home"))
  site.put(Buffer.from("{"))
  await enter(retry)
  await expect(page.locator("h1")).toHaveText("Publication unavailable")
  site.put("busy")
  await enter(retry)
  await expect(link("Aruna Grid Systems")).toBeVisible()
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(3)
})

test("C3 keyboard offer sorting and result ordering have an announcement",async({page,site})=>{
  await page.goto(site.url+"#/open?closing=today")
  const sort=page.getByRole("combobox",{name:"Sort by"})
  await tabTo(page,sort)
  await page.keyboard.press("i")
  await page.keyboard.press("Enter")
  await expect(sort).toHaveValue("size")
  await expect(page.locator("tbody tr").first()).toContainText("Prism Harbour")
  const summary=page.locator("main [role=status]")
  await expect(summary).toContainText("Issue size")
  await expect(summary).toContainText("ascending")
  await tabTo(page,page.getByRole("button",{name:/Ascending/}))
  await page.keyboard.press("Enter")
  await expect(summary).toContainText("descending")
  await expect(page.locator("tbody tr").first()).toContainText("Aruna")
  expect(site.reads.filter(s=>s==="current.json")).toHaveLength(1)
})

test("C3 text, focus and essential input boundaries meet contrast thresholds",async({page,site})=>{
  await page.goto(site.url+"#/results")
  await expect(page.locator("tbody tr").first()).toBeVisible()
  const ratios=await page.evaluate(()=>{
    const luminance=(s:string)=>s.match(/\d+/g)!.slice(0,3).reduce((sum,n,i)=>{
      const v=Number(n)/255
      return sum+[.2126,.7152,.0722][i]!*(v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
    },0)
    const onWhite=(color:string)=>1.05/(luminance(color)+.05)
    const css=(s:string)=>getComputedStyle(document.querySelector(s)!)
    return {text:["h1",".sub",".gain",".loss",".action"].map(s=>onWhite(css(s).color)),
      fields:["input","select"].map(s=>onWhite(css(s).borderTopColor))}
  })
  await page.keyboard.press("Tab")
  const focus=await page.evaluate(()=>getComputedStyle(document.activeElement!).outlineColor)
  expect(focus).toBe("rgb(24, 93, 200)")
  console.log("Contrast on white",ratios)
  expect(Math.min(...ratios.text)).toBeGreaterThanOrEqual(4.5)
  expect(Math.min(...ratios.fields)).toBeGreaterThanOrEqual(3)
})

test("C3 keyboard changes offers, follows the calculation, returns, then recovers",async({page,site})=>{
  const enter=async(el:Locator)=>{await tabTo(page,el);await page.keyboard.press("Enter")}
  const update=async(mode:string)=>{
    site.put(mode)
    const read=page.waitForResponse(r=>r.url().endsWith("current.json"))
    await enter(page.locator(".review button"))
    await read
    await expect(page.locator(".review button")).toHaveText("Check for updates")
  }
  const open=async(name:string)=>{
    await page.keyboard.press("/")
    await expect(page.getByRole("searchbox")).toBeFocused()
    await page.keyboard.type(name)
    await enter(page.locator(".choice").first())
    await expect(page.locator("h1")).toContainText(name)
  }
  const main=page.locator("main")
  site.put("empty")
  await page.goto(site.url)
  await enter(page.getByRole("link",{name:"Neelora Mobility"}))
  await update("amended")
  await expect(main).toContainText("16 Apr 2026")
  await open("Pavan")
  await enter(page.getByText("How listing gains work"))
  await expect(page.locator("#benchmark")).toBeFocused()
  await enter(page.getByRole("button",{name:"Back",exact:true}))
  await expect(page.getByText("How listing gains work")).toBeFocused()
  await update("corrected")
  await expect(main).toContainText("+₹23.00")
  await update("pending")
  await expect(main).toContainText("Awaiting NSE opening price")
  await open("Tara")
  await expect(main).toContainText("−₹6.00")
  await open("Aakar")
  await update("removed")
  await expect(page.locator("h1")).toHaveText("Page unavailable")
  await update("reactivated")
  await expect(page.locator("h1")).toHaveText("Aakar Ceramics")
})
