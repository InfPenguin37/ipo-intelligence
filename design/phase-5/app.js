'use strict';
const $ = selector => document.querySelector(selector);
const icons = {
  eye:'M2 12Q12 -4 22 12Q12 28 2 12Z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
  down:'M6 9l6 6 6-6', right:'M9 6l6 6-6 6', arrow:'M4 12h16m-6-6 6 6-6 6',
  back:'M20 12H4m6-6-6 6 6 6', close:'M6 6l12 12M6 18 18 6',
  menu:'M3 6h18M3 12h18M3 18h18',
  search:'M17 10a7 7 0 1 1-14 0 7 7 0 1 1 14 0m-2 5 6 6',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 7v5l3 2',
  calendar:'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2ZM3 10h18M8 3v4m8-4v4M8 15h2m4 0h2',
  results:'M4 3v18h17M9 16v-5m5 5V5m5 11V8',
  controls:'M4 7h5m4 0h7M4 17h9m4 0h3M9 4v6m8 4v6',
  check:'m4 12 5 5L20 6', sort:'M8 20V4L4 8m12-4v16l4-4',
  info:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M12 11v5M12 8v.2'
};
const icon = name => `<svg class="i-${name}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="${icons[name]}"/></svg>`;
const esc = value => String(value).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const date = (value,short=false) => value ? new Date(value+'T00:00:00+05:30').toLocaleDateString('en-IN',
  {timeZone:'Asia/Kolkata',day:'numeric',month:'short',year:short?undefined:'numeric'}) : 'Not reported';
const when = (d,t) => date(d)+', '+t+' IST';
const fmt = (n,digits=2) => n.toLocaleString('en-IN',{minimumFractionDigits:digits,maximumFractionDigits:digits});
const numeric = n => fmt(n,Number.isInteger(n)?0:2);
const rupee = n => n==null?'Not reported':'₹'+fmt(n);
const multi = n => n==null?'Not reported':fmt(n).replace('-','−')+'×';
const amount = x => x.size==null?'Not reported':'₹'+numeric(x.size)+' crore';
function band(x) {
  if(x.low==null) return x.high==null?'Not reported':'Up to ₹'+numeric(x.high);
  return x.high==null?'From ₹'+numeric(x.low):'₹'+numeric(x.low)+' – ₹'+numeric(x.high);
}
function signed(n,pct=false) {
  if(n==null) return 'Unavailable';
  const sign=n>0?'+':n<0?'−':'';
  const val=Math.abs(n);
  const small=val>0 && val<.01;
  return sign+(pct?'':'₹')+fmt(val,small?Math.min(12,Math.ceil(-Math.log10(val))+1):2)+(pct?'%':'');
}
const tone = n => n>0?'gain':n<0?'loss':'';
const outcome = x => !x.verified?'Pending':x.gain>0?'Gain':x.gain<0?'Loss':'Flat';
const tag = (text,theme='') => `<span class="tag ${theme}">${text}</span>`;
const caption = text => `<span class="caption">${text}</span>`;
const label = name => `<span class="cell-label">${name}</span>`;
const destinations = {home:'Home',open:'Open IPOs',upcoming:'Upcoming',results:'Listing results',method:'Methodology'};
const popup = $('#popup');
let data,route,filters,loadTimer;
let opener;
const isLate = () => data.today>data.cutoff;
const link = (page,params={})=>{
  const query=new URLSearchParams({mode:data.mode,...params});
  if(query.get('mode')==='busy') query.delete('mode');
  for(const [k,v] of [...query]) if(!v) query.delete(k);
  return '#'+page+(query.size?'?'+query:'');
};
const action=(page,title,params={})=>`<a class="action" href="${link(page,params)}">${title} ${icon('arrow')}</a>`;
function previous(defaultPage='home') {
  const from=history.state?.from?.url;
  return `<a class="action return" href="${from?esc(from):link(defaultPage)}">${icon('back')} ${from?'Back':'Back to '+destinations[defaultPage]}</a>`;
}
function shell() {
  const nav = Object.entries(destinations).map(([page,name])=>
    `<a class="navlink" href="${link(page)}" ${page===route?'aria-current="page"':''}>${name}</a>`).join('');
  $('header').innerHTML=`
    <div class="review"><div class="wrap spread">
      <div class="flex"><strong>${icon('eye')} Fictional preview</strong><span class="clock">${when(data.today,data.reader)}</span></div>
      <button id="scenarios" aria-haspopup="dialog" aria-label="Preview scenarios, ${scenarios[data.mode]}">${icon('controls')}${scenarios[data.mode]}${icon('down')}</button>
    </div></div>
    <div class="mast"><div class="nav wrap">
      <a class="logo" href="${link('home')}"><img src="mark.svg" alt="">IPO Intelligence</a>
      <nav aria-label="Primary" class="menu">${nav}</nav>
      <div class="flex"><button id="search" class="search" aria-label="Search all IPOs" aria-haspopup="dialog">${icon('search')}<span>Search IPOs</span><kbd>/</kbd></button>
      <button class="icon" id="menu" aria-label="Open navigation" aria-haspopup="dialog">${icon('menu')}</button></div>
    </div></div>`;
  $('footer').innerHTML=`<div class="spread"><p class="sub">Indian mainboard IPOs · Fictional preview · All times in IST</p>${action('method','Methodology')}</div>`;
  $('#menu').onclick=()=>show('Navigation','<nav aria-label="Mobile">'+nav+'</nav>');
  $('#scenarios').onclick=()=>show('Preview scenarios',Object.entries(scenarios).map(([key,title])=>
    `<button class="choice" data-scenario="${key}" aria-pressed="${data.mode===key}">${title}${data.mode===key?icon('check'):''}</button>`).join(''));
  $('#search').onclick=search;
}
function show(title,body) {
  opener=document.activeElement;
  popup.innerHTML=`<div class="cap spread"><h2 id="dialog-heading">${title}</h2><button id="dismiss" aria-label="Close" class="icon">${icon('close')}</button></div>${body}`;
  $('#dismiss').onclick=()=>popup.close();
  popup.showModal();
  popup.scrollTop=0;
}
function matches(x,q) {
  const norm=s=>s.trim().toLowerCase().replace(/\s+/g,' ');
  return norm(x.name+' '+x.id).includes(norm(q||''));
}
function search() {
  show('Search all IPOs',`<div class="line"><label>Issuer name or ID<input id="keyword" type="search" autocomplete="off" maxlength="160"></label></div><div id="hits"></div>`);
  const field=$('#keyword');
  field.oninput=()=>{
    const rows=data.all.filter(x=>matches(x,field.value));
    $('#hits').innerHTML=rows.map(x=>`<a class="choice" href="${link('issue/'+x.id)}">${x.name} ${idSuffix(x)} ${caption(state(x))}</a>`).join('')||
      '<p class="line">No matches. Try another name.</p>';
  };
  field.oninput(); field.focus();
}
function coverage() {
  const status=isLate()?'Last check':data.calendar==='complete'?'Calendar <span class="checked">checked</span>':'Calendar '+data.calendar;
  return `<details class="coverage"><summary>${icon('clock')} <span>${status} <span class="${isLate()?'':'full-date'}">${date(day)}, </span>${data.attempt} IST</span> ${icon('down')}</summary>
    <p>Last complete calendar · ${when(data.complete,'07:05')} · ${calendar}</p>
    <p>Data as of ${when(day,data.asOf)} · Published ${when(day,data.published)}</p>
    <p>Activation · ${data.activated?when(day,data.activated):'Unverified in this format'}</p>
  </details>`;
}
function heading(title,extra='',count=null) {
  return `<div class="spread heading"><div><h1>${title}${count==null?'':` <span class="count">${count}</span>`}</h1>${coverage()}</div>${extra}</div>`;
}
function state(x) {
  if(isLate() && ['Open','Closing today','Upcoming'].includes(x.status))
    return (x.status==='Upcoming'?'Upcoming':'Open')+' as of '+date(day);
  return x.status;
}
const idSuffix=x=>x.id.startsWith('sol-')? ' · '+x.id:'';
function initials(x) {
  return `<span class="badge c${x.colour}" aria-hidden="true">${x.name.split(' ').slice(0,2).map(w=>w[0]).join('')}</span>`;
}
function company(x,sub='') {
  return `<div class="issuer">${initials(x)}<div><a id="row-${x.id}" href="${link('issue/'+x.id)}">${x.name}${idSuffix(x)}</a>${sub?caption(sub):''}</div></div>`;
}
const closing = x => !isLate() && x.status==='Closing today' ? tag(icon('clock')+'Closing today','amber'):
  (isLate()?'Scheduled close ':'')+date(x.end);
function demandCell(x,i,compact=false) {
  const d=demandFor(x,data)[i];
  const value=d.hidden?'Not available for publication':multi(d.value);
  const flags=[d.carried?'Carried':'',d.stale?'Stale':'',!d.session?'Last reported':''].filter(Boolean);
  return `<span class="${d.value==null?'sub':'strong'}">${value}</span>`+(d.value==null?'':caption(
      (compact && !isLate()?'':date(d.date)+' · ')+d.time+' IST')+(flags.length?caption(`<span class="warn">${flags.join(' · ')}</span>`):''));
}
function cell(name,body,style='') {
  return `<td class="${style}">${label(name)}${body}</td>`;
}
function grid(type,headers,rows) {
  return `<table class="grid ${type}"><thead><tr>${headers.map(([name,key,style=''])=>{
    const selected=key && filters.sort===key;
    return `<th scope="col" class="${style}" ${selected?'aria-sort="'+(filters.dir==='desc'?'descending':'ascending')+'"':''}>
      ${key?`<button data-sort="${key}">${name}${selected?(filters.dir==='desc'?' ↓':' ↑'):icon('sort')}</button>`:name}</th>`;
    }).join('')}<th class="go" aria-label="Details"></th></tr></thead><tbody>${rows.join('')}</tbody></table>`;
}
const row=(x,body,sub='')=>`<tr class="clickable"><td>${company(x,sub)}</td>${body}<td class="go">${icon('right')}</td></tr>`;
function offers(rows,full=false) {
  const key=k=>full?k:null;
  const header=[['Company',key('name')],['Closes',key('end')],['Price band',key('low'),'num'],['Issue size',key('size'),'num'],
    ...categories.slice(0,full?4:1).map((c,i)=>[i===0?(full?'Overall':'Subscribed'):c,key('d'+i),'num'])];
  return grid(full?'offers full':'offers',header,rows.map(x=>row(x,
    cell(isLate()?'':'Closes',closing(x),'close-cell')+cell('Price band',band(x),'num')+cell('Issue size',amount(x),'num size-cell')+
    categories.slice(0,full?4:1).map((c,i)=>cell(i===0?'Subscribed':c,demandCell(x,i,true),'num demand')).join(''))));
}
function strip(title,page,symbol,content) {
  return `<section class="panel"><div class="cap spread"><h2>${icon(symbol)}${title}</h2>${action(page,'View all')}</div>${content}</section>`;
}
function openingRows() {
  if(isLate()) return '<p class="line">The next opening cannot be confirmed from this old calendar. Check the dated list for previously announced offers.</p>';
  const rows=data.upcoming.filter(x=>x.start>data.today).slice(0,3);
  return rows.map(x=>`<div class="line spread clickable">${company(x)}<b>${date(x.start)}</b></div>`).join('')||
    '<p class="line">No future openings announced in this calendar.</p>';
}
function recent() {
  return data.listings.filter(x=>x.verified).slice(0,3).map(x=>`
   <div class="line spread clickable">${company(x,x.venue+' · '+date(x.listing))}
     <div class="recent ${tone(x.gain)}"><b>${signed(x.pct,true)}</b><span>${signed(x.gain)} / share</span></div></div>`).join('');
}
function home() {
  const rows=data.active;
  return heading(isLate()?'Open as of '+date(day):'Open mainboard IPOs',rows.length>5?action('open','View all '+rows.length+' IPOs'):'',rows.length)+
    (rows.length?`<div class="panel">${offers(rows.slice(0,5))}</div>`:noOpen())+
    `<div class="split block secondary">
      ${strip(isLate()?'Announced openings':'Next openings','upcoming','calendar',openingRows())}
      ${strip('Recent listing gains','results','results',recent())}
    </div>`;
}
function upcoming() {
  const rows=data.upcoming;
  return heading(isLate()?'Upcoming as of '+date(day):'Upcoming IPOs','',rows.length)+
    (rows.length?`<div class="panel">${grid('upcoming',[['Company'],['Opens'],['Closes'],['Expected listing'],['Price band',null,'num'],['Issue size',null,'num']],
      rows.map(x=>row(x,cell('Opens',date(x.start),'strong')+cell('Closes',date(x.end))+cell('Expected listing',date(x.listing))+
        cell('Price band',band(x),'num')+cell('Issue size',amount(x),'num'))))}</div>`:noFuture())+
    `<div class="split block">
      <section class="panel"><h2 class="cap">Awaiting dates</h2>${exception(data.exceptions[0])}</section>
      <section class="panel"><h2 class="cap">Bidding closed · Awaiting listing</h2>${exception(data.exceptions[4])}</section>
    </div><section class="panel block"><h2 class="cap">Paused or withdrawn</h2>${data.exceptions.slice(1,4).map(exception).join('')}</section>`;
}
function exception(x) {
  return `<div class="spread line clickable">${company(x)}${x.listing?'Expected '+date(x.listing):tag(state(x),'grey')}</div>`;
}

const openKeys = {end:'Closing date',name:'Company',low:'Lower price',size:'Issue size',d0:'Overall',d1:'Retail',d2:'QIB',d3:'NII'};
const resultKeys = {listing:'Listing date',name:'Company',price:'Issue price',opening:'Open price',gain:'Gain per share',pct:'Gain %'};
function priceFact(x,n) {
  return x.reason==='Not available for publication' ? 'Withheld' : rupee(n);
}
function resultsGrid(rows) {
  return grid('results',[['Company','name'],['Listing date','listing'],['Issue price','price','num'],['Open price','opening','num'],['Gain / share','gain','num'],['Gain %','pct','num']],
    rows.map(x=>row(x,cell('Listing date',date(x.listing))+cell('Issue price',priceFact(x,x.price),'num')+
      cell('Open price',priceFact(x,x.opening),'num')+
      (x.verified?cell('Gain / share',signed(x.gain),'num strong '+tone(x.gain))+cell('Gain %',signed(x.pct,true),'num strong '+tone(x.pct)):
        `<td colspan="2" class="num warn pending">${x.reason}</td>`),x.venue||'Unconfirmed venue')));
}
function summary() {
  const list=data.listings, verified=list.filter(x=>x.verified);
  const pct=verified.map(x=>x.pct).filter(x=>x!=null).sort((a,b)=>a-b);
  const n=pct.length, mean=n?pct.reduce((a,b)=>a+b,0)/n:null;
  const median=n?(pct[Math.floor((n-1)/2)]+pct[Math.floor(n/2)])/2:null;
  const figures=[['Verified',verified.length],['Due pending',list.length-verified.length],
    ...['Gain','Loss','Flat'].map(s=>[s,verified.filter(x=>outcome(x)===s).length]),
    ['Mean gain',signed(mean,true)],['Median gain',signed(median,true)]];
  return `<section class="panel pad stack"><div class="spread"><h2>All published results</h2>
      <span class="sub">${date(verified.at(-1).listing)} – ${date(verified[0].listing)}</span></div>
    <dl class="totals">${figures.map(([k,v])=>`<div><dt>${k}</dt><dd>${v}</dd></div>`).join('')}</dl>
    <p class="sub">As of ${when(day,data.asOf)} · Mean and median use ${n} defined percentages, excluding pending results and zero issue prices. Filters affect history only.</p></section>`;
}
function withheld(forecast) {
  return `<section class="panel pad block stack"><h2>${forecast?'Listing gain forecast':'Forecast accuracy'}</h2>
    <p><strong>Unavailable.</strong> ${forecast?'Forecasts are paused while the method is evaluated. The figures above are reported observations.':'No forecasts are published for comparison. The results here measure actual listing gains.'}</p>
    ${action('method','About forecasts',{topic:'forecasts'})}</section>`;
}
function controls(results) {
  const searchField=(key,name,type='text')=>`<label class="${key==='q'?'wide':''}">${name}<input type="${type}" id="${key}" value="${esc(filters[key]||'')}"
    ${type==='number'?'step="any"':type==='search'?'placeholder="Company or ID" maxlength="160"':''}></label>`;
  const options=(key,name,values)=>`<label>${name}<select id="${key}">${values.map(([value,text])=>
    `<option value="${value}" ${filters[key]===value?'selected':''}>${text}</option>`).join('')}</select></label>`;
  return `<div class="toolbar">${searchField('q','Search IPOs','search')}
    ${results?searchField('from','Listed from','date')+searchField('to','Through','date')+
       options('result','Outcome',['All','Gain','Loss','Flat','Pending','Undefined %'].map(k=>[k,k])):
       searchField('min','Min ₹ crore','number')+searchField('max','Max ₹ crore','number')+
       options('closes','Closing',[['','All dates'],['day',isLate()?date(day):'Today']])}
    ${options('sort','Sort by',Object.entries(results?resultKeys:openKeys))}
    <button class="control" id="direction" aria-label="Reverse sort order">${filters.dir==='desc'?'↓ Desc':'↑ Asc'}</button>
    <button id="reset" class="action">Reset</button></div>`;
}
function readFilters(params) {
  const results=route==='results', keys=results?resultKeys:openKeys;
  const p=Object.fromEntries(params);
  return {q:(p.q||'').slice(0,160),sort:Object.hasOwn(keys,p.sort)?p.sort:results?'listing':'end',
    dir:['asc','desc'].includes(p.dir)?p.dir:results?'desc':'asc',
    min:p.min && Number.isFinite(+p.min)?p.min:'',max:p.max && Number.isFinite(+p.max)?p.max:'',
    from:/^\d{4}-\d\d-\d\d$/.test(p.from)?p.from:'',to:/^\d{4}-\d\d-\d\d$/.test(p.to)?p.to:'',
    result:['Gain','Loss','Flat','Pending','Undefined %'].includes(p.result)?p.result:'All',
    closes:p.closes==='day'?'day':'',page:Number.isInteger(+p.page)&&+p.page>0?+p.page:1};
}
function listingPage(results) {
  if(!results && !data.active.length) return heading('Open IPOs')+noOpen();
  return heading(results?'Listing results':isLate()?'Open as of '+date(day):'Open IPOs','',results?null:data.active.length)+
    (results?summary():'')+`<section class="panel ${results?'block':''}">
    <div class="pad stack">${results?'<div class="spread"><h2>Listing history</h2>'+action('method','How gains work',{topic:'gains'})+'</div>':''}
    ${controls(results)}<div id="row-count" role="status" class="sub"></div></div>
    <div id="rows"></div></section>`+(results?withheld(false):'');
}
function sorted(rows) {
  const {sort,dir}=filters;
  const val=x=>/^d\d$/.test(sort)?demandFor(x,data)[+sort[1]].value:x[sort];
  return [...rows].sort((a,b)=>{
    const l=val(a),r=val(b);
    if((l==null)!==(r==null)) return l==null?1:-1;
    const delta=typeof l==='string'?l.localeCompare(r):(l??0)-(r??0);
    return (dir==='desc'?-delta:delta)||data.all.indexOf(a)-data.all.indexOf(b);
  });
}
function fillRows() {
  const results=route==='results';
  const {q,from,to,result,min,max,closes}=filters;
  const invalid=results?from && to && from>to:min && max && +min>+max;
  const rows=sorted((results?data.listings:data.active).filter(x=>matches(x,q) && (results?
    (!from||x.listing>=from)&&(!to||x.listing<=to)&&(result==='All'||result===outcome(x)||(result==='Undefined %'&&x.verified&&x.pct==null)):
    (!min||x.size>=+min)&&(!max||x.size<=+max)&&(!closes||x.end===day))));
  const n=results?10:5, pages=Math.ceil(rows.length/n);
  const page=filters.page=Math.max(1,Math.min(filters.page,pages));
  const current=rows.slice((page-1)*n,page*n);
  $('#row-count').textContent=invalid?'The lower bound must come first.':rows.length+' matching '+(rows.length===1?'IPO':'IPOs')+
    (rows.length?' · '+(results?'Prices in ₹ per share. Dates for pending results are expected.':'Subscription times on '+date(day)+' · Prices per share'):'');
  $('#rows').innerHTML=rows.length?(results?resultsGrid(current):offers(current,true))+
    (pages>1?`<div class="pager spread"><button class="control" data-page="-1" ${page===1?'disabled':''}>Previous</button>Page ${page} of ${pages}
      <button class="control" data-page="1" ${page===pages?'disabled':''}>Next</button></div>`:''):
    '<div class="empty"><h2>No matching IPOs</h2><button class="control" id="clear">Reset filters</button></div>';
}
function bindList() {
  if(!$('#rows')) return;
  fillRows();
  $('.toolbar').oninput=e=>{
    filters[e.target.id]=e.target.value;
    filters.page=1;
    syncFilters();
  };
}
function syncFilters() {
  fillRows();
  history.replaceState(history.state,'',link(route,filters));
  $('#sort').value=filters.sort;
  $('#direction').textContent=filters.dir==='desc'?'↓ Desc':'↑ Asc';
}
function resetList() {
  filters=readFilters([]);
  history.replaceState(history.state,'',link(route));
  render();
  $('#q')?.focus();
}
function facts(pairs) {
  return '<dl class="facts">'+pairs.map(([label,value])=>`<div><dt>${label}</dt><dd>${value}</dd></div>`).join('')+'</dl>';
}
function calculation(x) {
  const help=action('method','How listing gains work',{topic:'gains'});
  if(x.verified) return `<section class="panel pad stack calculation"><h2>${x.venue} opening result</h2>
    <div class="formula">${rupee(x.opening)} − ${rupee(x.price)} = <strong class="${tone(x.gain)}">${signed(x.gain)}</strong></div>
    <p>${outcome(x)} per share · <b class="${tone(x.gain)}">${x.pct==null?'Percentage undefined because the issue price is ₹0.00':signed(x.pct,true)}</b></p>
    <p class="sub">Opening price minus final issue price · Verified ${when(x.listing,x.verifiedTime)}</p>${help}</section>`;
  const reason=x.reason||(!x.listing?'Listing date not reported':'Listing not due at this cutoff');
  return `<section class="panel pad stack"><h2>Opening result</h2><p class="warn">${reason}</p>
    ${x.venue?`<p>${x.venue} benchmark · Issue price ${priceFact(x,x.price)} · Open ${priceFact(x,x.opening)}</p>`:
      x.price!=null?`<p>Final issue price · ${rupee(x.price)} per share</p>`:''}
    ${x.venues==='NSE, BSE'?'<p>Dual listing. Only the NSE opening price counts.</p>':''}${help}</section>`;
}
function termSources(x) {
  const currentPrice=x.price!=null, opening=x.opening!=null;
  return `<details class="rule"><summary>Sources and times ${icon('down')}</summary>
    <div class="stack sub"><p>${calendar} · Name, published terms, venues and scheduled dates · ${data.activated?when(day,'07:05')+' · Recorded 07:06 IST':'Individual receipt times unavailable in this format'}</p>
    ${currentPrice?`<p>Final issue price · ${exchange} · ${when(x.listing,'09:00')}${opening?' · Carried':''}</p>`:''}
    ${opening?`<p>${x.venue} open · ${exchange} · ${when(x.listing,x.verifiedTime)}</p>`:''}
    <p>Public offer ID · ${x.id}</p></div></details>`;
}
function terms(x) {
  return `<section class="panel pad stack"><h2>Offer timeline</h2>
    ${facts([['Opens',date(x.start)],[isLate()?'Scheduled close':'Closes',date(x.end)],[x.verified?'Listed':'Expected listing',date(x.listing)],
      ['Price band per share',band(x)],['Issue size',amount(x)],['Exchanges',x.venues||'Unconfirmed']])}
    ${termSources(x)}</section>`;
}
function demand(x) {
  const session=x.unknownSession?'Session start unknown':x.id==='pavan'?'Last reported after close':'Session 10:00 – 17:00 IST';
  return `<section class="panel pad stack"><h2>Subscription demand</h2>
    ${x.demand?`<p class="sub">${session} · ${date(x.id==='pavan'?x.end:day)}</p>
    ${facts(categories.map((c,i)=>[c,demandCell(x,i)]))}
    <details><summary>Sources and times ${icon('down')}</summary>
    ${demandFor(x,data).map(d=>`<p class="sub">${d.name} · ${d.value==null?d.hidden?'Not available for publication':'Not reported':d.source+' · '+when(d.date,d.time)}</p>`).join('')}
    <p class="sub">Session notice · ${exchange} · ${when(x.start,'09:00')}</p></details>`:'<p class="sub">No subscription figures reported.</p>'}
    ${action('method','Understand demand',{topic:'demand'})}</section>`;
}
function milestones(x) {
  const records=milestonesFor(x);
  if(!records.length) return '';
  return `<section class="panel block"><h2 class="cap">Subscription milestones</h2>
    <table class="grid milestones"><thead><tr><th>Event · IST</th>${categories.map(k=>'<th class="num">'+k+'</th>').join('')}</tr></thead>
    <tbody>${records.map(([n,role,t,values])=>`<tr><td><b>${role}</b>${caption(when(apr(n),t))}
      ${values?`<details><summary>Evidence ${icon('down')}</summary>${caption(exchange+' · All groups · '+date(apr(n))+' · Published '+t.slice(0,3)+'02 · Observed '+t.slice(0,3)+'04 · Recorded '+t.slice(0,3)+'05 IST')}</details>`:''}</td>
      ${values?values.map((v,i)=>cell(categories[i],multi(v),'num')).join(''):'<td colspan="4" class="warn pending">No close captured</td>'}</tr>`).join('')}</tbody></table></section>`;
}
function financials(x) {
  const rows=statementFor(x);
  return `<section class="panel pad block stack"><h2>Company financials</h2>
    ${rows.length?`<p class="sub">Incomplete statement. Periods and reporting bases differ. Compare each figure only within its own scope.</p>
      ${rows.map(([name,v,year,basis,unit,obs])=>`<div class="spread rule">
      <div><b>${name}</b>${caption(year+' · '+basis)}</div>
      <div><b>${unit?(v<0?'−':'')+'₹'+fmt(Math.abs(v))+' crore':fmt(v)+' · Unit unknown'}</b>
      ${caption(issuer+' · '+when(obs,'08:15'))}</div></div>`).join('')}`:'<p class="sub">No financial figures reported.</p>'}</section>`;
}
function detail(id) {
  const x=data.all.find(x=>x.id===id);
  if(!x) return unavailable('IPO unavailable','This ID is absent from this publication.');
  const live=data.active.includes(x);
  return `<div class="spread">${previous(live?'open':x.verified||x.reason?'results':'upcoming')}<button class="action" id="switch">Change IPO ${icon('search')}</button></div>
    <div class="detail-head stack"><div class="flex">${tag(state(x),live && !isLate()?'amber':'grey')}${caption(x.venues||'Venue unconfirmed')}</div>
    <h1>${x.name}${idSuffix(x)}</h1>
    ${live?`<p class="lead">${isLate()?'Scheduled close':'Closes'} <b>${date(x.end)}</b> · Overall subscription <b>${demandCell(x,0)}</b></p>`:''}
    ${coverage()}</div>
    ${x.verified||x.reason?calculation(x):''}
    <div class="split block">${terms(x)}${demand(x)}</div>
    ${milestones(x)}${financials(x)}
    ${!x.verified&&!x.reason?'<div class="block">'+calculation(x)+'</div>':''}
    ${withheld(true)}`;
}

function methodology() {
  const topics=[
    ['gains','Listing gains',`<p>The listing gain per share is the exchange opening price minus the final issue price paid on allotment. The price band and closing price play no part.</p>
      <div class="notice info"><strong>₹120 − ₹98 = +₹22 per share</strong><p>Divide ₹22 by ₹98 and multiply by 100 to get +22.45%. A flat opening gives ₹0.00. A zero issue price leaves the percentage undefined.</p></div>
      <p>The National Stock Exchange (NSE) is the benchmark for NSE and dual listings. Use BSE only for confirmed BSE-only listings. If the NSE open is missing, the result stays pending.</p>${action('results','Explore listing results')}`],
    ['dates','Calendar and timing',`<p>Dates follow Indian Standard Time (IST). Open describes bidding dates. Only a published session establishes hours. A listing date alone cannot verify a price. Results due by the snapshot date include unresolved prices but exclude withdrawn, suspended and postponed offers.</p>
      <p>The calendar is expected daily at 07:00 IST with a grace period until 07:30. Partial coverage may omit offers. A delayed snapshot keeps its original dates. These fictional examples never refresh from a provider.</p>`],
    ['demand','Subscription demand',`<p>A multiple compares bids with shares available in that category. Retail covers individual retail bidders. QIB means qualified institutional buyers. NII means non-institutional investors. Demand does not predict a listing gain.</p>
      <p>Checks are expected every half hour in eligible sessions. Carried means an earlier source still supplies this field. A reading at least 45 minutes old during a documented session is stale. Outside a session we show the last report. Missing opening and closing observations stay missing.</p>`],
    ['terms','Offer and financial terms',`<p>Issue size is the total offer value. One crore equals ten million. PAT means profit after tax. A standalone statement covers the entity alone. Consolidated figures include its subsidiaries. Each period and unit applies only to the figure alongside it.</p>`],
    ['sources','Sources and updates',`<p>Fictional calendar, Fictional issuer and Fictional exchange identify the sample sources. A sourced fact may be entered by an operator. Attribution identifies the source, not the entry method. Only permitted facts appear.</p>
      <p>Observation is when a source was read. Recording is when that evidence was stored. Publication creates the public file and activation makes it available. New supplied facts replace earlier ones. Missing facts can retain a dated earlier receipt. Unpublished values stay unavailable.</p>`],
    ['forecasts','Forecasts and accuracy','<p>Forecasts are paused while the method is evaluated. No forecasts are published for comparison. Listing history measures actual opening results, so its averages cannot measure prediction accuracy.</p>']
  ];
  return previous()+`<div class="detail-head stack"><h1>Methodology</h1><p class="sub">How to read Indian mainboard IPO data</p></div>
    <div class="guide"><nav class="panel pad stack" aria-label="On this page"><h2>On this page</h2>${topics.map(([id,name])=>action('method',name,{topic:id})).join('')}</nav>
    <article class="panel pad">${topics.map(([id,name,text])=>`<section id="${id}" tabindex="-1" class="stack"><h2>${name}</h2>${text}</section>`).join('')}${previous()}</article></div>`;
}
function render() {
  clearTimeout(loadTimer);
  const [path,raw]=location.hash.slice(1).split('?');
  route=path||'home';
  const params=new URLSearchParams(raw);
  data=reviewDay(Object.hasOwn(scenarios,params.get('mode'))?params.get('mode'):'busy');
  filters=readFilters(params);
  shell();
  const pages={home,open:()=>listingPage(false),upcoming,results:()=>listingPage(true),method:methodology};
  const page=()=>Object.hasOwn(pages,route)?pages[route]():route.startsWith('issue/')?detail(route.slice(6)):unavailable('Page unavailable','Check the link or go back to Home.');
  $('main').innerHTML=display(page);
  document.title=($('h1')?.textContent||'Preview')+' · IPO Intelligence';
  bindList();
  if($('#switch')) $('#switch').onclick=search;
  if(route==='method' && params.get('topic')) {
    const section=[...document.querySelectorAll('article section')].find(s=>s.id===params.get('topic'));
    if(section) {section.focus();section.scrollIntoView();return}
  }
  const saved=history.state;
  const focus=saved?.focus && document.getElementById(saved.focus);
  if(focus) focus.focus({preventScroll:true});
  else $('main').focus({preventScroll:true});
  window.scrollTo(0,saved?.y||0);
}
history.scrollRestoration='manual';
function move(url,focus) {
  const from={url:location.hash||'#home',y:scrollY,focus};
  history.replaceState({...history.state,...from},'');
  if(route==='method' && url.startsWith('#method')) history.replaceState({from:history.state.from},'',url);
  else history.pushState({from},'',url);
  render();
}
function changeScenario(mode) {
  const params=new URLSearchParams(location.hash.split('?')[1]);
  params.delete('mode');
  const url=link(route,{...Object.fromEntries(params),mode:mode==='busy'?'':mode});
  history.replaceState(null,'',url);
  render();
  $('#announcement').textContent=scenarios[mode]+' preview';
}
popup.addEventListener('click',e=>{if(e.target===popup)popup.close()});
document.addEventListener('keydown',e=>{
  if(e.key==='/' && !popup.open && !e.ctrlKey && !e.metaKey && !e.altKey &&
      !e.target.matches('input,select') && !$('#search').disabled) {
    e.preventDefault();$('#search').focus();search();
  }
});
document.addEventListener('click',e=>{
  const target=e.target.closest('a,button');
  if(!target) {
    if(!e.target.closest('summary,details') && !window.getSelection().toString())
      e.target.closest('.clickable')?.querySelector('a')?.click();
    return;
  }
  if(target.dataset.scenario) {
    popup.close();changeScenario(target.dataset.scenario);
  } else if(target.id==='reset'||target.id==='clear') resetList();
  else if(target.dataset.sort||target.id==='direction') {
    const chosen=target.dataset.sort||filters.sort;
    filters.dir=filters.sort===chosen && filters.dir==='asc'?'desc':'asc';
    filters.sort=chosen; filters.page=1;syncFilters();
    if(target.dataset.sort) document.querySelector('[data-sort="'+chosen+'"]').focus();
  } else if(target.dataset.page) {
    filters.page+=Number(target.dataset.page);syncFilters();
    $('#rows .issuer a')?.focus();
  } else if(target.tagName==='A' && !e.metaKey && !e.ctrlKey && !e.shiftKey && !e.altKey) {
    e.preventDefault();
    if(target.classList.contains('skip')) {$('main').focus();return}
    const focus=popup.open?opener?.id:target.id;
    if(popup.open) popup.close();
    if((target.id==='return'||target.classList.contains('return')) && history.state?.from) history.back();
    else move(target.getAttribute('href'),focus);
  }
});
window.addEventListener('popstate',()=>{if(popup.open)popup.close();render()});


function noFuture() {
  return '<section class="panel empty"><h2>No future openings announced</h2><p>The calendar has no confirmed opening dates ahead.</p></section>';
}
function noOpen() {
  const next=data.upcoming[0];
  return `<section class="panel empty"><h2>No IPOs open on ${date(day)}</h2>
    <p>${next?'Next opening · '+next.name+' · '+date(next.start):'No future opening dates announced.'}</p>
    ${action('upcoming','See upcoming IPOs')}</section>`;
}
function unavailable(title,copy) {
  return `<section class="panel empty"><h1>${title}</h1><p>${copy}</p>${action('home','Go to Home')}</section>`;
}
function display(page) {
  const mode=data.mode;
  const failure=['invalid','offline','loading'].includes(mode);
  $('#search').disabled=failure;
  if(failure && route!=='method') {
    const [title,copy]={
      offline:['Calendar unavailable','You are offline. No dated publication is available to confirm this list.'],
      invalid:['Publication unavailable','This file could not be read. No offers or results can be confirmed.'],
      loading:['Loading preview…','Waiting for the fictional publication. You can leave this example at any time.']
    }[mode];
    if(mode==='loading') loadTimer=setTimeout(()=>changeScenario('offline'),3000);
    return `<section class="panel empty"><h1>${title}</h1><p>${copy}</p>
      <button class="control" data-scenario="busy">Restore busy day</button></section>`;
  }
  const note={
    stale:'Stale information · This publication is dated '+when(day,data.asOf)+'. The daily calendar is overdue. Status, demand and opening dates may have changed.',
    partial:'Partial calendar · Some offers may be missing. The last complete check was '+when(data.complete,'07:05')+'. The calendar is overdue.',
    failed:'Calendar update failed at '+when(day,data.attempt)+'. Showing the complete calendar checked at 07:05 IST earlier the same day.'
  }[mode];
  return (note?'<div role="status" class="notice">'+note+'</div>':'')+page();
}
render();
