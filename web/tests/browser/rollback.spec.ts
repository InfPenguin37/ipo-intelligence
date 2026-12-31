import {test,expect} from "@playwright/test"
import {spawn} from "node:child_process"
import {once} from "node:events"
import {cpSync,mkdtempSync,readFileSync,renameSync,rmSync,writeFileSync,statSync} from "node:fs"
import {join,resolve} from "node:path"
import {tmpdir} from "node:os"
import {reference} from "../scenarios"

test("J16 restore the tested shell after a failed switch without reverting data",async({page,context})=>{
  const dir=mkdtempSync(join(tmpdir(),"fallback-"))
  const file=join(dir,"current.json")
  const good=join(dir,"tested","dist")
  const bad=join(dir,"candidate","dist")
  const v=(n:number)=>readFileSync("../tests/fixtures/hosting/publication-v"+n+".json")
  const start=(dist:string)=>{
    const child=spawn("python",["../scripts/preview_phase5.py","--dist",dist,"--publication",file,"--port","0"],{
      env:{...process.env,IPO_HOME:dir,PYTHONPATH:resolve("../src"),IPO_FORECAST_LEDGER_PATH:join(dir,"ledger.csv"),
        IPO_ENABLE_AUTOMATION:"0",IPO_ENABLE_SCRAPERS:"0"},
    })
    const exit=once(child,"exit")
    let stderr=""
    child.stderr.on("data",chunk=>{stderr+=chunk})
    return {child,exit,error:()=>stderr,ready:Promise.race([
      once(child.stdout,"data").then(([b])=>b.toString().trim() as string),exit.then(()=>""),
    ])}
  }
  let current:ReturnType<typeof start>|undefined
  let allowed=""
  const paths:string[]=[]
  const external:string[]=[]
  try{
    cpSync("dist",good,{recursive:true})
    cpSync("dist",bad,{recursive:true})
    writeFileSync(join(bad,".vite","manifest.json"),"{")
    writeFileSync(file,v(1))
    await context.route("**/*",route=>{
      const url=route.request().url()
      if(!allowed||!url.startsWith(allowed)){external.push("blocked");return route.abort()}
      paths.push(url.slice(allowed.length))
      return route.continue()
    })
    await page.clock.setFixedTime(new Date(reference))
    async function load(){
      current=start(good)
      allowed=await current.ready
      expect(allowed).toMatch(/^http:\/\/127\.0\.0\.1:\d+\/$/)
      const response=await page.goto(allowed+"#/ipo/fictional%3A1")
      expect(response?.headers()["cache-control"]).toBe("no-store")
      await expect(page.locator("h1")).toHaveText("Example IPO")
      await page.locator(".coverage summary").click()
    }
    await load()
    await expect(page.locator(".coverage")).toContainText("Unverified in this format")
    writeFileSync(file+".tmp",v(2))
    renameSync(file+".tmp",file)
    const verified=statSync(file)
    await page.getByText("Check for updates").click()
    await expect(page.locator(".coverage")).not.toContainText("Unverified in this format")
    await page.getByText("Sources and times").click()
    await expect(page.locator(".rule")).toContainText("Recorded 6 Apr 2026")
    const t=performance.now()
    current!.child.kill()
    await current!.exit
    const stopped=performance.now()
    current=start(bad)
    expect(await current.ready).toBe("")
    expect((await current.exit)[0]).toBe(2)
    expect(current.error()).toContain("Cannot open the requested loopback preview")
    expect(current.error()).not.toContain(dir)
    const refused=performance.now()
    await load()
    await expect(page.locator(".coverage")).not.toContainText("Unverified in this format")
    await page.getByText("Sources and times").click()
    await expect(page.locator(".rule")).toContainText("Recorded 6 Apr 2026")
    console.log("Rollback milliseconds", {stop:stopped-t,refusal:refused-stopped,total:performance.now()-t})
    expect(readFileSync(file).equals(v(2))).toBe(true)
    expect(statSync(file)).toMatchObject({ino:verified.ino,mtimeMs:verified.mtimeMs})
    expect(paths.filter(p=>p==="current.json")).toHaveLength(3)
    expect(paths).toHaveLength(9)
    expect(external).toEqual([])
  } finally {
    if(current){current.child.kill();await current.exit}
    rmSync(dir,{recursive:true,force:true})
  }
})
