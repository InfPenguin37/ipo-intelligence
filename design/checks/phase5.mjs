// Standalone 5A walkthrough. Requires only Node and a local Chrome executable.
import {spawn} from 'node:child_process';
import {mkdtempSync, mkdirSync, writeFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {once} from 'node:events';
import assert from 'node:assert/strict';

const base='http://127.0.0.1:4172/';
const profile=mkdtempSync(join(tmpdir(),'ipo-preview-'));
const chrome=spawn(process.env.CHROME||'/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',[
  '--headless=new','--no-first-run','--no-default-browser-check','--disable-sync','--disable-background-networking',
  '--disable-component-update','--disable-default-apps','--disable-extensions','--disable-breakpad',
  '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1',
  '--user-data-dir='+profile,'--remote-debugging-pipe','about:blank'
],{stdio:['ignore','ignore','pipe','pipe','pipe']});
const events=[],errors=[],pending=new Map();
let seq=0,session,buffer='',log='';
chrome.stderr.on('data',d=>log=(log+d).slice(-900));
chrome.on('exit',()=>{ for(const item of pending.values()) item.reject(Error(log)); });
chrome.stdio[4].setEncoding('utf8').on('data',chunk=>{
  buffer+=chunk;
  let end;
  while((end=buffer.indexOf('\0'))>=0) {
    const msg=JSON.parse(buffer.slice(0,end)); buffer=buffer.slice(end+1);
    if(msg.id) {
      const item=pending.get(msg.id);
      pending.delete(msg.id);
      if(msg.error)item.reject(Error(msg.error.message));
      else item.resolve(msg.result);
    } else if(msg.method==='Runtime.exceptionThrown') errors.push(msg.params.exceptionDetails.exception?.description);
    else if(msg.method==='Network.requestWillBeSent') events.push(msg.params.request.url);
    else if(msg.method==='Fetch.requestPaused') {
      const {requestId,request}=msg.params;
      const ok=request.url.startsWith(base);
      if(!ok) errors.push('External request '+request.url);
      send(ok?'Fetch.continueRequest':'Fetch.failRequest',ok?{requestId}:{requestId,errorReason:'BlockedByClient'});
    }
  }
});
function send(method,params={}) {
  return new Promise((resolve,reject)=>{
    const id=++seq;
    pending.set(id,{resolve,reject});
    chrome.stdio[3].write(JSON.stringify({id,method,params,sessionId:session})+'\0');
  });
}
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function js(expression) {
  const res=await send('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});
  if(res.exceptionDetails)throw Error(res.exceptionDetails.exception.description+' in '+expression);
  return res.result.value;
}
async function until(expression) {
  for(let i=0;i<100;i++) {if(await js(expression))return;await wait(25)}
  throw Error('Timeout '+expression+' '+errors.join(', '));
}
const viewport=(width,height)=>send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:width<=640});
async function visit(hash='home') {
  await send('Page.navigate',{url:base+'?visit='+seq+'#'+hash});
  await until('document.readyState==="complete" && document.querySelector("h1")!==null && location.hash==='+JSON.stringify('#'+hash));
  await wait(60);
}
const text=()=>js('document.body.innerText');
const click=async s=>{await js(`document.querySelector('${s}').click()`);await wait(35)};
const input=async (s,v)=>js(`(()=>{const f=document.querySelector('${s}');f.value=${JSON.stringify(v)};f.dispatchEvent(new Event("input",{bubbles:true}))})()`);
async function key(key,code,shift=false) {
  for(const type of ['keyDown','keyUp']) await send('Input.dispatchKeyEvent',{type,key,code:key,windowsVirtualKeyCode:code,text:key==='Enter'&&type==='keyDown'?String.fromCharCode(13):'',modifiers:shift?8:0});
  await wait(30);
}
async function shot(name,dir='/private/tmp',full=false) {
  const {width,height}=await js('({width:innerWidth,height:document.documentElement.scrollHeight})');
  const out=await send('Page.captureScreenshot',{format:'png',captureBeyondViewport:full,...(full?{clip:{x:0,y:0,width,height,scale:1}}:{})});
  writeFileSync(join(dir,name+'.png'),Buffer.from(out.data,'base64'));
}
async function main() {
  console.log((await send('Browser.getVersion')).product);
  const {targetId}=await send('Target.createTarget',{url:'about:blank'});
  session=(await send('Target.attachToTarget',{targetId,flatten:true})).sessionId;
  for(const api of ['Page','Runtime','Network','Fetch'])await send(api+'.enable');
  await send('Network.setCacheDisabled',{cacheDisabled:true});
  if(process.argv[2]==='sample') {
    for(const [w,h] of [[1440,900],[390,844]]) {
      await viewport(w,h);await visit(process.argv[3]);await shot('sample-'+w);
    }
  } else if(process.argv[2]==='gallery') await gallery();
  else if(process.argv[2]==='layouts') await layouts();
  else await walkthrough();
  assert.deepEqual(errors,[]);
  // Chrome reports its built-in calendar glyph as a data URL.
  const network=events.filter(url=>!url.startsWith('data:image/svg+xml;base64,'));
  assert.ok(network.length && network.every(url=>url.startsWith(base)));
  console.log(network.length+' page requests, loopback only, no JS exceptions');
}
try {await main()} finally {
  session=undefined;
  if(chrome.exitCode===null) {
    const closed=once(chrome,'exit');
    await send('Browser.close').catch(()=>chrome.kill());
    await closed;
  }
  rmSync(profile,{recursive:true,force:true,maxRetries:2});
}

async function walkthrough() {
  await viewport(390,844);await visit();
  const has=async (...words)=>{
    const current=(await text()).replace(/\s+/g,' ');
    for(const word of words) assert.ok(current.includes(word),word+' missing in '+current.slice(0,350));
  };
  const absent=async (...words)=>{
    const current=await text();
    for(const word of words) assert.ok(!current.includes(word),'Unexpected '+word);
  };
  const scenario=async name=>{await click('#scenarios');await click('[data-scenario="'+name+'"]')};
  const active=()=>js('document.activeElement.id');
  await has('Open mainboard IPOs','Aruna Grid Systems','Closing today','8.42×');
  assert.equal(await js('document.querySelectorAll(".offers tr.clickable").length'),5);
  assert.ok(await js('document.querySelector(".offers tbody tr").getBoundingClientRect().bottom<844'));
  await click('#row-aruna');await has('Offer timeline','8.42×','Closes','10 Apr 2026');
  await click('.return');assert.equal(await active(),'row-aruna');
  console.log('1. First offer and focus return passed');
  await scenario('empty');await has('No IPOs open','Next opening · Neelora Mobility · 13 Apr 2026');
  await click('.empty a');await click('#row-neel');await has('13 Apr 2026','Expected listing');
  await scenario('amended');await has('Neelora Mobility India','16 Apr 2026');await absent('13 Apr 2026');
  await visit('upcoming?mode=none');await has('No future openings announced','sol-1','sol-2','Withdrawn','Suspended');
  console.log('2. No open, amended date, exceptions and no future passed');
  await visit('issue/aakar');await click('.split section:nth-child(2) summary');
  await has('Carried · Stale','5.00×','0.00×','−1.00×','Not reported','Fictional exchange · 10 Apr 2026, 10:00 IST');
  await scenario('decreased');await has('12.00×');await scenario('busy');await has('0.00×');await absent('12.00×');
  await scenario('tied');await has('Carried');await absent('Stale');
  await scenario('withheld');await has('Not available for publication');await absent('5.00×');
  await visit('issue/aruna');await has('FY2026','FY2025','−₹4.65','Unit unknown','Fictional issuer · 7 Apr 2026, 08:15 IST');
  await click('#switch');await input('#keyword','Meridian');await click('#hits a');await has('Session start unknown');await absent('Aruna Grid','−₹4.65');
  console.log('3. Receipt scope, replacement, zero, withheld, stale and financial periods passed');
  await has('Listing gain forecast','Forecasts are paused');
  await visit('results');await has('Forecast accuracy','No forecasts are published','24','6','23 defined');
  const totals=await js('document.querySelector(".totals").innerText');
  await input('#result','Flat');await has('3 matching','0.00%','₹0.00');await absent('Pavan Solar');
  await input('#result','Undefined %');await has('1 matching','Aerova','+₹10.00','Unavailable');
  await click('#row-aero');await has('Percentage undefined');await click('.return');
  await click('#reset');await input('#from','2026-04-10');await input('#to','2026-04-10');await has('3 matching');
  assert.equal(await js('document.querySelector(".totals").innerText'),totals);
  await click('#reset');await input('#q','no such issuer');await has('No matching');await click('#clear');
  await click('[data-page="1"]');await has('Page 2 of 3');
  await input('#q','Rekha');await has('1 matching','Rekha Office Parks');
  console.log('4. Withheld sections, flat, undefined, global summary, date filters and search passed');
  await visit('home');await click('#row-pavan');
  await has('₹120.00 − ₹98.00 = +₹22.00','+22.45%','Daily close · Final','No close captured');
  await click('.calculation a');await has('₹120 − ₹98','dual listings');
  await click('.guide nav a:nth-of-type(2)');await click('.return');await has('Pavan Solar');
  await scenario('corrected');await has('+₹23.00','+23.47%');await absent('+₹22.00','₹120.00');
  await scenario('pending');await has('Awaiting NSE opening price');await absent('+₹23.00');
  await visit('issue/suri');await has('Awaiting NSE opening price','Only the NSE','Back to Listing results');
  await visit('issue/amaltas');await has('Not available for publication','Issue price Withheld');
  await visit('issue/tara');await has('BSE opening result','−₹6.00','−6.00%');
  console.log('5. Formula, benchmark, single current result, milestone gap and pending passed');
  await viewport(1440,900);await visit('open');await input('#q','a');await input('#closes','day');
  await has('2 matching');await click('[data-sort="size"]');
  assert.equal(await js('document.querySelector("#rows a").id'),'row-prism');
  await click('#row-prism');await click('.return');
  assert.equal(await active(),'row-prism');
  assert.equal(await js('document.querySelector("#q").value'),'a');
  assert.equal(await js('document.querySelector("#sort").value'),'size');
  await input('#min','900');await input('#max','1400');await has('1 matching','Aruna');
  await click('#reset');await click('[data-page="1"]');await has('Aakar','0.00×','Carried');
  await send('Page.reload');await wait(200);await has('Page 2 of 2','Aakar');
  await js('history.back()');await wait(100);await js('history.forward()');await wait(100);await has('Page 2 of 2');
  console.log('6. Sort, range, focus, page and history restoration passed');
  await visit('home?mode=stale');await has('Stale information','Open as of','Scheduled close','cannot be confirmed');await absent('Closing today');
  await scenario('failed');await has('Calendar update failed','earlier the same day');
  await scenario('partial');await has('Partial calendar','overdue');
  await click('#row-aruna');await scenario('removed');await has('IPO unavailable');await absent('Aruna');
  await scenario('invalid');await has('Publication unavailable');
  await scenario('loading');await has('Loading preview');await wait(3300);await has('Calendar unavailable');await absent('Aruna');
  await click('main [data-scenario="busy"]');await has('Aruna Grid Systems');
  await visit('issue/unknown');await has('IPO unavailable');await click('.empty a');await has('Open mainboard IPOs');
  await visit('issue/pavan?mode=legacy');await click('summary');await has('Unverified in this format');
  console.log('7. Stale, failed, partial, missing ID, bounded wait, offline and recovery passed');
}


async function layouts() {
  await viewport(390,844);await visit();
  await send('Emulation.setEmulatedMedia',{features:[{name:'prefers-reduced-motion',value:'reduce'}]});
  assert.ok(await js('matchMedia("(prefers-reduced-motion: reduce)").matches'));
  const active=()=>js('document.activeElement.id');
  await js('document.querySelector("#menu").focus()');await key('Enter',13);
  assert.equal(await active(),'dismiss');
  await key('Tab',9);assert.equal(await js('document.activeElement.textContent'),'Home');
  await key('Escape',27);assert.equal(await active(),'menu');
  await key('Enter',13);await key('Tab',9);await key('Tab',9);await key('Enter',13);
  await until('location.hash==="#open"');
  await key('Tab',9);
  assert.ok(await js('document.activeElement.matches("summary:focus-visible")'));
  assert.ok(await js('parseInt(getComputedStyle(document.activeElement).outlineWidth)>=2'));
  await key('Enter',13);await until('!!document.querySelector("details[open]")');
  await key('Tab',9);assert.equal(await active(),'q');
  console.log('Keyboard menu, Escape, navigation, visible focus, disclosure and search passed');
  await visit('issue/aruna?mode=loading');await click('main button');await wait(3100);
  assert.ok((await text()).includes('Aruna Grid Systems'));
  console.log('Interrupted wait cannot replace the recovered issuer');
  const problems=[];
  for(const [w,h,scale] of [[320,740,1],[390,844,1],[768,1024,1],[844,390,1],[1024,768,1],[1060,900,1],[1152,900,1],[1440,900,1],[390,844,2],[1440,900,2]]) {
    await viewport(w,h);
    for(const hash of ['home','open','upcoming','results','issue/aruna','issue/pavan','method','home?mode=long','open?page=2','issue/aakar','issue/aruna?mode=long']) {
      await visit(hash);
      if(scale===2) await js('document.documentElement.style.fontSize="200%"');
      const checks=await js(`(()=>{
        const report=[];
        if(document.documentElement.scrollWidth>innerWidth+1) report.push('page '+document.documentElement.scrollWidth);
        for(const el of document.querySelectorAll('td,.issuer a,.navlink,button,.caption,.tag,.logo,.toolbar label,.cell-label')) {
          const box=el.getBoundingClientRect();
          if(!box.width || !el.innerText.trim())continue;
          if(el.scrollWidth>el.clientWidth+3 && el.clientWidth>0)report.push('overflow '+el.tagName+' '+el.innerText.slice(0,16));
          if(el.matches('td.demand,.cell-label') && box.width<60 && getComputedStyle(el).display!=='inline') report.push('cramped '+el.innerText.slice(0,14));
        }
        return [...new Set(report)];
      })()`);
      if(checks.length)problems.push([w,scale,hash,checks]);
    }
  }
  if(problems.length) console.log(problems.slice(0,18));
  assert.equal(problems.length,0);
  console.log('110 viewport / text size checks passed');
  const luminance=hex=>hex.match(/../g).map(pair=>parseInt(pair,16)/255)
    .map(v=>v<=.04045?v/12.92:((v+.055)/1.055)**2.4)
    .reduce((a,v,i)=>a+v*[.2126,.7152,.0722][i],0);
  for(const [ink,bg] of [['142236','f7f8fa'],['4b5c70','f7f8fa'],['174ea6','eaf0f9'],['805000','fff4db'],['ab2936','ffffff'],['12643b','f1f6ff'],['185dc8','eaf0f9'],['354f75','eaf0f9']]) {
    const ratio=(luminance(bg)+.05)/(luminance(ink)+.05);
    console.log(ink,bg,ratio.toFixed(2));
    assert.ok(ratio>=4.5);
  }
}

async function gallery() {
  const dir=process.argv[3]||'docs/roadmap/05A-evidence';
  mkdirSync(dir,{recursive:true});
  const screens={'home':'home','open':'open','upcoming':'upcoming','open-detail':'issue/aruna',
    'verified-detail':'issue/pavan','results':'results','methodology':'method'};
  const capture=async (name,path,w,h,full=false)=>{
    await viewport(w,h);
    await visit(path);
    assert.ok(await js('document.documentElement.scrollWidth<=innerWidth'));
    const file=name+'-'+w+'x'+h;
    await shot(file,dir,full);
    console.log(file);
  };
  for(const [w,h] of [[390,844],[1440,900]]) {
    for(const [name,path] of Object.entries(screens)) await capture('busy-'+name,path,w,h);
    for(const [name,path] of Object.entries({'busy-home':'home','busy-results':'results','busy-verified-detail':'issue/pavan'}))
      await capture(name+'-full',path,w,h,true);
  }
  for(const [name,path,w,h] of [
    ['stale-home','home?mode=stale',390,844],['pending-detail','issue/suri',390,844],
    ['empty-home','home?mode=empty',390,844],['long-detail','issue/aruna?mode=long',320,740],
    ['corrected-detail','issue/pavan?mode=corrected',1440,900],['busy-home','home',768,1024],
    ['busy-open','open?page=2',844,390],['busy-home','home',320,740],
    ['busy-demand','issue/aakar',390,844],['failed-home','home?mode=offline',390,844]
  ]) await capture(name,path,w,h,name==='busy-demand');
}
