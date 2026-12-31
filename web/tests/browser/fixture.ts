import {test as base,expect,type Page} from "@playwright/test"
import {spawn} from "node:child_process"
import {once} from "node:events"
import {mkdtempSync, readFileSync, writeFileSync, renameSync, rmSync} from "node:fs"
import {tmpdir} from "node:os"
import {resolve,join} from "node:path"
import {reference,publication} from "../scenarios"

type Site = {url:string, put:(mode:string|Buffer)=>void, reads:string[], file:string}
const cache = new Map<string,Buffer>()
function documentBytes(mode:string) {
  if (!cache.has(mode)) {
    cache.set(mode,/^v[12]$/.test(mode) ? readFileSync("../tests/fixtures/hosting/publication-"+mode+".json")
      : publication(mode).bytes)
  }
  return cache.get(mode)!
}

export const test = base.extend<{site:Site}>({
  site:async ({page,context},use)=>{
    const dir = mkdtempSync(join(tmpdir(),"ipo-preview-"))
    const file = join(dir,"current.json")
    function put(mode:string|Buffer) {
      writeFileSync(file+".tmp",typeof mode==="string"?documentBytes(mode):mode)
      renameSync(file+".tmp",file)
    }
    put("busy")
    const server = spawn("python",["../scripts/preview_phase5.py","--dist","dist","--publication",file,"--port","0"],{
      env:{...process.env,PYTHONPATH:resolve("../src"),IPO_HOME:dir,IPO_ENABLE_SCRAPERS:"0",IPO_ENABLE_AUTOMATION:"0"},
      stdio:["ignore","pipe","inherit"],
    })
    const done = once(server,"exit")
    try {
      const url:string = await Promise.race([once(server.stdout,"data").then(([s])=>s.toString().trim()),
        done.then(()=>{throw Error("Preview stopped before readiness")})])
      expect(url).toMatch(/^http:\/\/127\.0\.0\.1:\d+\/$/)
      const reads:string[]=[], errors:string[]=[]
      page.on("pageerror",err=>errors.push(err.name))
      await context.route("**/*",route=>{
        const target = route.request().url()
        if (!target.startsWith(url)) {errors.push("Unexpected origin");return route.abort()}
        reads.push(target.slice(url.length))
        return route.continue()
      })
      await page.clock.setFixedTime(new Date(reference))
      await use({url,put,reads,file})
      expect(errors).toEqual([])
    } finally {
      server.kill()
      await done
      rmSync(dir,{recursive:true,force:true})
    }
  },
})
export {expect}
export async function check(page:Page, status=200) {
  const wait = page.waitForResponse(r=>r.url().endsWith("/current.json"))
  await page.getByRole("button",{name:/Check for updates|Retry/}).click()
  expect((await wait).status()).toBe(status)
  await expect(page.getByRole("button",{name:/Check for updates|Retry/})).toBeVisible()
}
