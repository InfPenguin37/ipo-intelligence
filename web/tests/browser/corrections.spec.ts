import {unlinkSync} from "node:fs"
import {check, expect, test} from "./fixture"

for (const [name, boundary, hash, label] of [
  ["midnight", "2026-04-11T00:00:00", "", "Open as of 10 Apr 2026"],
  ["calendar grace", "2026-04-11T07:30:00", "", "Calendar overdue"],
  ["session start", "2026-04-11T10:00:00", "ipo/fictional%3A3", "Within a documented session"],
  ["45 minutes", "2026-04-10T11:15:00", "ipo/fictional%3A1", "Stale"],
  ["session close", "2026-04-10T17:00:00", "ipo/fictional%3A1", "Outside session"],
] as const) {
  test("P1 first load straddles " + name, async ({page, site}) => {
    const edge = Date.parse(boundary + "+05:30")
    await page.clock.install({time: new Date(edge - 5000)})
    await page.clock.pauseAt(new Date(edge - 150))
    // Hold the real request across the boundary, well inside the old one-second tolerance.
    await page.route(site.url + "current.json", async request => {
      await page.clock.fastForward(300)
      await request.continue()
    }, {times: 1})
    await page.goto(site.url + "#/" + hash)
    await expect(page.getByText("Check for updates")).toBeVisible()
    await expect(page.locator("main")).toContainText(label)
    if (name === "midnight") {
      await page.clock.fastForward(3600000)
      await check(page, 304)
      await expect(page.locator("main")).not.toContainText("Closing today")
      await expect(page.locator("h1")).toContainText(label)
    }
    if (name === "session close") await expect(page.locator("main")).not.toContainText("Stale")
  })
}

test("P1 unchanged bytes still advance the display and schedule the next boundary", async ({page,site}) => {
  await page.goto(site.url)
  await expect(page.locator("h1")).toContainText("Open mainboard IPOs")
  await page.clock.setFixedTime(new Date("2026-04-11T07:29:59+05:30"))
  await check(page, 304)
  await expect(page.locator("h1")).toContainText("Open as of 10 Apr 2026")
  await expect(page.locator("main")).not.toContainText("Calendar overdue")
  await page.clock.setFixedTime(new Date("2026-04-11T07:30:00+05:30"))
  await check(page, 304)
  await expect(page.locator("main")).toContainText("Calendar overdue")
  expect(site.reads.filter(s => s === "current.json")).toHaveLength(3)
})

for (const minutes of [29, 30, 90]) {
  test("P2 opened hidden for " + minutes + " minutes", async ({page, site}) => {
    await page.addInitScript(() => Object.defineProperty(document, "hidden", {value:true, configurable:true}))
    await page.goto(site.url + "#/ipo/fictional%3A20")
    await expect(page.locator("h1")).toHaveText("Pavan Solar Systems")
    unlinkSync(site.file)
    await page.clock.setFixedTime(new Date(Date.parse("2026-04-10T11:00:00+05:30") + minutes * 60000))
    await page.evaluate(() => {
      Object.defineProperty(document, "hidden", {value:false, configurable:true})
      document.dispatchEvent(new Event("visibilitychange"))
      document.dispatchEvent(new Event("visibilitychange"))
    })
    if (minutes >= 30) {
      await expect(page.locator("h1")).toHaveText("Publication unavailable")
      expect(await page.content()).not.toContain("Pavan Solar Systems")
      expect(site.reads.filter(s => s === "current.json")).toHaveLength(2)
      site.put("corrected")
      await check(page)
      await expect(page.locator(".calculation")).toContainText("+₹23.00")
    } else {
      await expect(page.locator("h1")).toHaveText("Pavan Solar Systems")
      expect(site.reads.filter(s => s === "current.json")).toHaveLength(1)
    }
  })
}

test("P3 an optional minute timestamp stays available across conditional and replacement reads", async ({page,site}) => {
  site.put("minute")
  const first = page.waitForResponse(r => r.url().endsWith("/current.json"))
  await page.goto(site.url)
  expect((await first).status()).toBe(200)
  await expect(page.locator("h1")).toContainText("Open mainboard IPOs")
  await page.locator(".coverage summary").click()
  await expect(page.locator(".coverage")).toContainText("Planned refresh · 10 Apr 2026, 11:30 IST")
  await expect(page.locator(".coverage time").last()).toHaveAttribute("datetime","2026-04-10T11:30+05:30")
  await check(page,304)
  site.put("busy")
  await check(page)
  await expect(page.locator(".coverage")).not.toContainText("Planned refresh")
})

for (const [width,height] of [[390,844], [1440,900]] as const) {
  test("P4 pagination, Back and Forward restore the reading position at " + width, async ({page,site}) => {
    await page.setViewportSize({width,height})
    await page.goto(site.url+"#/results?outcome=verified&sort=gain")
    const next = page.getByRole("button",{name:"Next"})
    const first = page.locator("tbody tr a").first()
    await next.focus()
    const previousScroll = await page.evaluate(() => scrollY)
    expect(previousScroll).toBeGreaterThan(0)
    await page.keyboard.press("Enter")
    const pager = page.getByRole("navigation",{name:"Pages"})
    const announcement = page.locator("main [role=status]")
    await expect(pager).toBeVisible()
    await expect(pager).toContainText("Page 2 of 2")
    await expect(announcement).toContainText("Page 2 of 2")
    await expect(first).toBeFocused()
    await expect(first).toBeInViewport()
    await page.goBack()
    await expect(next).toBeFocused()
    await expect.poll(() => page.evaluate(() => scrollY)).toBe(previousScroll)
    await page.goForward()
    await expect(first).toBeFocused()
    await expect(first).toBeInViewport()
    await expect(page.getByRole("combobox",{name:"Outcome"})).toHaveValue("verified")
    await page.getByRole("button",{name:"Previous"}).click()
    await expect(pager).toBeVisible()
    await expect(pager).toContainText("Page 1 of 2")
    await expect(announcement).toContainText("Page 1 of 2")
    await expect(first).toBeFocused()
    await expect(first).toBeInViewport()
    await page.goBack()
    await expect(page.getByRole("button",{name:"Previous"})).toBeFocused()
    expect(site.reads.filter(s=>s==="current.json")).toHaveLength(1)
  })
}

test("P5 consistent fractional prices and gains across detail, history and home", async ({page,site}) => {
  site.put("fractional")
  await page.goto(site.url+"#/ipo/fictional%3A20")
  await expect(page.locator(".formula")).toHaveText("₹98.004 − ₹98.00 = +₹0.004")
  await page.getByRole("link",{name:"Listing results",exact:true}).click()
  const row = page.getByRole("row").filter({hasText:"Pavan Solar Systems"})
  await expect(row).toContainText("₹98.004")
  await expect(row).toContainText("+₹0.004")
  await page.getByRole("link",{name:"Tara Alloy Works"}).click()
  await expect(page.locator(".formula")).toHaveText("₹99.999 − ₹100.012 = −₹0.013")
  await page.getByRole("link",{name:"Home",exact:true}).click()
  await expect(page.locator(".recent").nth(1)).toContainText("−₹0.013")
})

test("P4 returning to a removed row clamps the page and focuses a surviving result", async ({page,site}) => {
  await page.setViewportSize({width:390,height:844})
  await page.goto(site.url+"#/results?page=2")
  const first = page.locator("tbody tr a").first()
  await first.click()
  site.put("summary")
  await check(page)
  await expect(page.locator("h1")).toHaveText("Page unavailable")
  await page.goBack()
  await expect(page).not.toHaveURL(/page=2/)
  await expect(page.locator("tbody tr")).toHaveCount(6)
  await expect(first).toBeFocused()
  await expect(first).toBeInViewport()
})
