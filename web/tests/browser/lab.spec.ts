import {writeFileSync} from "node:fs"
import {test,expect} from "./fixture"
import {reference} from "../scenarios"

// Opt-in lab. Keep measurements out of the public build and ordinary functional suite.
const lab=process.env.IPO_PREVIEW_LAB
if(lab==="pilot" || lab==="full") test("C4 navigation and interaction measurements",async({browser,site},info)=>{
  test.setTimeout(480_000)
  const observations:object[]=[]
  for(const mobile of [true,false]){
    for(const [view,hash,selector] of [["home","","tbody tr a"],["detail","ipo/fictional%3A20",".formula"],
      ["results","results",".results tbody tr a"]] as const){
      for(let run=1;run<=(lab==="pilot"?1:5);run++){
        const context=await browser.newContext({viewport:mobile?{width:390,height:844}:{width:1440,height:900},
          timezoneId:"Asia/Kolkata",serviceWorkers:"block"})
        try {
          const p=await context.newPage()
          const requests:string[]=[],errors:string[]=[]
          await context.route("**/*",r=>{
            if(!r.request().url().startsWith(site.url)){errors.push("off origin");return r.abort()}
            requests.push(r.request().url().slice(site.url.length))
            return r.continue()
          })
          p.on("pageerror",e=>errors.push(e.name))
          // Pin only the business clock. Leave performance and paint observers native.
          await p.addInitScript(now=>{Date.now=()=>now},Date.parse(reference))
          const cdp=await context.newCDPSession(p)
          await cdp.send("Network.enable")
          if(mobile){
            await cdp.send("Emulation.setCPUThrottlingRate",{rate:4})
            await cdp.send("Network.emulateNetworkConditions",{offline:false,latency:150,
              downloadThroughput:200000,uploadThroughput:93750,connectionType:"cellular3g"})
          }
          await p.addInitScript(selector=>{
            const m={usable:0,shell:0,lcp:0,cls:0,lcpNode:"",interaction:0,shifts:[] as string[]}
            Object.assign(window,{measurements:m})
            let first=-Infinity,last=-Infinity,score=0
            new PerformanceObserver(list=>{
              for(const entry of list.getEntries()){
                m.lcp=entry.startTime
                const el=(entry as LargestContentfulPaint).element
                m.lcpNode=el?.closest("footer")?"footer":el?.tagName??""
              }
            }).observe({type:"largest-contentful-paint",buffered:true})
            new PerformanceObserver(list=>{
              for(const entry of list.getEntries()){
                const shift=entry as PerformanceEntry & {hadRecentInput:boolean,value:number}
                if(shift.hadRecentInput) continue
                for(const src of Reflect.get(shift,"sources")??[]) m.shifts.push(src.node?.nodeName??"unknown")
                if(shift.startTime-last>=1000 || shift.startTime-first>=5000){first=shift.startTime;score=0}
                score+=shift.value
                last=shift.startTime
                m.cls=Math.max(m.cls,score)
              }
            }).observe({type:"layout-shift",buffered:true})
            new MutationObserver((_,observer)=>{
              if(!m.shell && document.querySelector(".mast")) m.shell=performance.now()
              if(document.querySelector(selector)){
                observer.disconnect()
                requestAnimationFrame(()=>requestAnimationFrame(()=>{m.usable=performance.now()}))
              }
            }).observe(document,{subtree:true,childList:true})
          },selector)
          for (const visit of ["cold","warm"]){
            requests.length=0
            // Keep the same profile and connection pool. Reload the original deep link
            // before running the next set of tasks. Every response is no-store.
            await p.goto(site.url+"#/"+hash)
            if(visit==="warm") await p.reload()
            await expect(p.locator(selector).first()).toBeVisible({timeout:15000})
            await p.waitForFunction(()=>Reflect.get(window,"measurements").usable>0)
            const frames=()=>p.evaluate(()=>new Promise<void>(done=>
              requestAnimationFrame(()=>requestAnimationFrame(()=>requestAnimationFrame(()=>done())))))
            await frames()
            const metrics=await p.evaluate(()=>{
              const resources=[...performance.getEntriesByType("navigation"),...performance.getEntriesByType("resource")]
                .filter(r=>r.name.startsWith(location.origin)) as PerformanceResourceTiming[]
              return {...Reflect.get(window,"measurements"),resources:resources.map(r=>({
                path:new URL(r.name).pathname,body:r.encodedBodySize,decoded:r.decodedBodySize,transfer:r.transferSize,
                firstByte:r.responseStart-r.requestStart,duration:r.duration,
              }))}
            })
            expect(requests).toHaveLength(4)
            expect(metrics.resources).toHaveLength(4)
            expect(metrics.usable).toBeGreaterThan(metrics.shell)
            expect(metrics.lcp).toBeLessThanOrEqual(metrics.usable+200)
            expect(metrics.lcp).toBeGreaterThan(0)
            const interactions:Record<string,number>={}
            async function act(name:string,action:()=>Promise<unknown>){
              await p.evaluate(()=>{
                const m=Reflect.get(window,"measurements")
                m.interaction=0
                const events=new AbortController()
                const begin=()=>{
                  events.abort()
                  const start=performance.now()
                  requestAnimationFrame(()=>requestAnimationFrame(()=>{m.interaction=performance.now()-start}))
                }
                for(const k of ["keydown","click","input"]) document.addEventListener(k,begin,{capture:true,signal:events.signal})
              })
              await action()
              await frames()
              interactions[name]=await p.evaluate(()=>Reflect.get(window,"measurements").interaction)
              expect(interactions[name]).toBeGreaterThan(0)
            }
            await act("search",()=>p.keyboard.press("/"))
            await expect(p.getByRole("dialog")).toBeVisible()
            await p.keyboard.press("Escape")
            if(view==="results") await act("sort",()=>p.getByRole("combobox",{name:"Sort by"}).selectOption("gain"))
            const target=view==="detail"?p.getByText("How listing gains work"):p.locator("tbody tr a").first()
            await act("navigate",()=>target.click())
            await expect(p.locator(view==="detail"?"#benchmark":".detail-head")).toBeVisible()
            expect(requests).toHaveLength(4)
            expect(errors).toEqual([])
            const sample={mobile,view,run,visit,...metrics,interactions}
            observations.push(sample)
            if(lab==="pilot") console.log(JSON.stringify(sample))
            writeFileSync(info.outputPath("lab.json"),JSON.stringify(observations,null,2))
          }
        } finally {await context.close()}
      }
    }
  }
})
