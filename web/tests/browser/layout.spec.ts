import AxeBuilder from "@axe-core/playwright"
import {test, expect} from "./fixture"

const routes = [
  ["home",""], ["open","open"], ["upcoming","upcoming"], ["open-detail","ipo/fictional%3A1"],
  ["verified-detail","ipo/fictional%3A20"], ["results","results"], ["methodology","methodology"],
] as const
test("responsive routes and accessible controls",async({page,site},info)=>{
  const findings:string[]=[]
  async function scan(name:string) {
    const {violations} = await new AxeBuilder({page}).withTags(["wcag2a","wcag2aa","wcag21a","wcag21aa","wcag22aa"]).analyze()
    for (const v of violations) findings.push(name+" "+v.id+" "+v.nodes[0]?.target+" "+v.nodes[0]?.failureSummary)
  }
  for (const [name,path] of routes) {
    await page.goto(site.url+"#/"+path)
    await expect(page.getByRole("button",{name:"Check for updates"})).toBeVisible()
    await expect(page.locator("h1")).toHaveCount(1)
    for (const [width,height] of [[1440,900],[1024,768],[844,390],[768,1024],[390,844],[320,568]] as const) {
      await page.setViewportSize({width,height})
      const overflow = await page.evaluate(()=>document.documentElement.scrollWidth - innerWidth)
      expect.soft(overflow,name+" at "+width).toBeLessThanOrEqual(0)
      if (width===1440 || width===390) {
        await page.evaluate(()=>new Promise<void>(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
        await page.screenshot({path:info.outputPath(name+"-"+width+".png")})
        await scan(name+"-"+width)
      }
    }
  }
  await page.getByRole("button",{name:"Open navigation"}).click()
  await scan("menu")
  await page.getByRole("dialog").getByRole("link",{name:"Home"}).click()
  await page.getByRole("button",{name:"Search IPOs"}).click()
  await scan("search")
  await page.keyboard.press("Escape")
  await expect(page.getByRole("button",{name:"Search IPOs"})).toBeFocused()
  site.put("long")
  for (const [name,path] of [["long name","ipo/fictional%3A1"],["filtered","results?outcome=loss"],
      ["expired",""],["unavailable","open"]] as const) {
    if (name==="expired") await page.clock.setFixedTime(new Date("2027-01-01T02:05:00Z"))
    if (name==="unavailable") site.put(Buffer.from("invalid"))
    await page.goto(site.url+"#/"+path)
    await page.reload()
    await expect(page.getByRole("button",{name:/Check for updates|Retry/})).toBeVisible()
    if (name==="long name") {
      await expect(page.locator("h1")).toContainText("Fictionalxxx")
      await page.getByText("Sources and times").click()
    }
    if (name==="expired") await expect(page.locator("h1")).toContainText("Open as of")
    if (name==="unavailable") await expect(page.locator("h1")).toHaveText("Publication unavailable")
    await scan(name)
    expect(await page.evaluate(()=>document.documentElement.scrollWidth)).toBeLessThanOrEqual(320)
  }
  expect(findings).toEqual([])
})
