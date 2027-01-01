import {test, expect} from "@playwright/test"
import {spawn} from "node:child_process"
import {once} from "node:events"
import {createHash} from "node:crypto"
import {createInterface} from "node:readline"
import {get} from "node:http"
import {mkdtempSync,readFileSync,renameSync,rmSync,writeFileSync,unlinkSync} from "node:fs"
import {tmpdir} from "node:os"
import {join,resolve} from "node:path"
import {publication,reference} from "../scenarios"

const etag=(b:Buffer)=>'"'+createHash("sha256").update(b).digest("hex")+'"'
type Reading={code:number,bytes:number,ms:number,tag?:string}
function read(url:string,tag?:string){
  const start=performance.now()
  return new Promise<Reading>((done,fail)=>{
    const req=get(url,{agent:false,headers:tag?{"If-None-Match":tag}:{}},res=>{
      const chunks:Buffer[]=[]
      res.on("data",c=>chunks.push(c))
      res.on("error",fail)
      res.on("end",()=>{
        const body=Buffer.concat(chunks)
        if(!res.complete || (res.statusCode===200 && etag(body)!==res.headers.etag) ||
            (res.statusCode===304 && res.headers.etag!==tag) || (res.statusCode!==200 && body.length)){
          fail(Error("Invalid or mixed response"));return
        }
        done({code:res.statusCode!,ms:performance.now()-start,bytes:body.length,tag:res.headers.etag})
      })
    })
    req.setTimeout(15000,()=>req.destroy(Error("Timeout")))
    req.on("error",fail)
  })
}

if(process.env.IPO_PREVIEW_TRAFFIC==="1") test("J14 HTTP load, atomic switch and interrupted publication",async({page,context},info)=>{
  test.setTimeout(180000)
  const dir=mkdtempSync(join(tmpdir(),"traffic-"))
  const file=join(dir,"current.json")
  const busy=publication().bytes, corrected=publication("corrected").bytes, failed=publication("outage").bytes
  function replace(data:Buffer){
    writeFileSync(file+".tmp",data)
    renameSync(file+".tmp",file)
  }
  replace(busy)
  const child=spawn("python",["-u","tests/guarded_reader.py",file],{stdio:["pipe","pipe","inherit"],
    env:{...process.env,IPO_HOME:dir,IPO_FORECAST_LEDGER_PATH:join(dir,"ledger.csv"),
      PYTHONPATH:resolve("../src"),PYTHONDONTWRITEBYTECODE:"1",IPO_ENABLE_AUTOMATION:"0",IPO_ENABLE_SCRAPERS:"0"}})
  const exit=once(child,"exit")
  const lines=createInterface({input:child.stdout})[Symbol.asyncIterator]()
  const next=async()=>String((await lines.next()).value)
  try {
    const url=await next()
    expect(url).toMatch(/^http:\/\/127\.0\.0\.1:\d+\/$/)
    const reads:string[]=[]
    await context.route("**/*",r=>{
      const path=r.request().url()
      reads.push(path.slice(url.length))
      return path.startsWith(url)?r.continue():r.abort()
    })
    await page.clock.setFixedTime(new Date(reference))
    await page.goto(url)
    await expect(page.locator("tbody tr")).toHaveCount(5)
    const results=[]
    for(const [name,clients,total] of [["normal",10,10],["busy",25,25],["stress",25,250],["viral",50,1000]] as const){
      const records:Reading[]=[]
      if(name==="viral") replace(failed)
      for(let offset=0;offset<total;offset+=clients){
        const hold=offset===0
        const unavailable=name==="viral"&&offset===clients
        if(unavailable) unlinkSync(file)
        if(hold){
          child.stdin.write("hold\n")
          expect(await next()).toBe("armed")
        }
        const tag=etag(name==="viral"?failed:name==="stress"?corrected:busy)
        const pending=Promise.all(Array.from({length:clients},(_,i)=>
          read(url+"current.json",(i+offset)%3===2?tag:undefined)))
        if(hold){
          await Promise.race([pending.then(()=>{throw Error("No overlapping HTTP read")}),
            next().then(line=>expect(line).toBe("held"))])
          if(name==="busy") replace(corrected)
          const count=reads.length
          await page.getByRole("link",{name:"Listing results",exact:true}).click()
          await page.getByRole("combobox",{name:"Sort by"}).selectOption("gain")
          await page.getByRole("button",{name:"Next"}).click()
          await page.getByRole("searchbox").fill("Pavan")
          await page.getByRole("link",{name:"Pavan Solar Systems"}).click()
          await expect(page.locator(".formula")).toContainText(name==="normal"||name==="busy"?"+₹22.00":"+₹23.00")
          expect(reads.length).toBe(count)
          child.stdin.write("release\n")
        }
        const round=await pending
        for (const r of round){
          if(unavailable) {expect(r.code).toBe(503);expect(r.tag).toBeUndefined()}
          else {
            expect([200,304]).toContain(r.code)
            expect(name==="busy"?[etag(busy),etag(corrected)]:[tag]).toContain(r.tag)
          }
        }
        records.push(...round)
        if(unavailable) replace(failed)
        if(hold){
          await page.getByText("Check for updates").click()
          await expect(page.getByText("Check for updates")).toBeVisible()
          await expect(page.locator(".formula")).toContainText(name==="busy"||name==="stress"?"+₹23.00":"+₹22.00")
          if(name==="viral") await expect(page.locator(".notice")).toContainText("calendar check failed")
        }
      }
      const times=records.map(r=>r.ms).sort((a,b)=>a-b)
      const row={name,clients,total,ok:records.filter(r=>r.code===200).length,
        unchanged:records.filter(r=>r.code===304).length,unavailable:records.filter(r=>r.code===503).length,
        bytes:records.reduce((n,r)=>n+r.bytes,0),p50:times[Math.ceil(total*.5)-1],p95:times[Math.ceil(total*.95)-1],
        worst:times.at(-1)}
      console.log(JSON.stringify(row))
      results.push(row)
    }
    expect(reads.filter(r=>r==="current.json")).toHaveLength(5)
    expect(reads).toHaveLength(8)
    expect(readFileSync(file).equals(failed)).toBe(true)
    child.stdin.end()
    expect((await exit)[0]).toBe(0)
    writeFileSync(info.outputPath("traffic.json"),JSON.stringify(results,null,2))
  } finally {
    child.kill()
    await exit
    rmSync(dir,{force:true,recursive:true})
  }
})
