// Display examples only. No transport, real records or operational data.
const scenarios = {
  busy: 'Busy day', empty: 'No open IPOs', stale: 'Delayed update', offline: 'Offline',
  corrected: 'Corrected result', partial: 'Partial calendar', failed: 'Failed calendar',
  none: 'No dates ahead', amended: 'Amended dates', long: 'Long name',
  decreased: 'Earlier demand', tied: 'Tied receipts', withheld: 'Withheld field',
  removed: 'Removed issuer', invalid: 'Invalid file', loading: 'Slow loading',
  legacy: 'Older format', pending: 'Result pending'
};
const day = '2026-04-10';
const apr = n => n ? '2026-04-' + String(n).padStart(2, '0') : null;
const exchange = 'Fictional exchange', calendar = 'Fictional calendar', issuer = 'Fictional issuer';
const categories = ['Overall','Retail','QIB','NII'];
const longName = 'Vistara Loomworks and Industrial Filtration Systems for High Altitude Water Recovery and Circular Manufacturing Infrastructure Services of the Deccan Limited';

function reviewDay(mode) {
  const late = mode === 'stale';
  const set = {
    mode, today: late ? apr(14) : day, cutoff: day, reader: '11:00',
    asOf: '10:55', published: '10:57', activated: mode === 'legacy' ? null : '10:58',
    complete: mode === 'partial' ? apr(9) : day,
    attempt: mode === 'failed' ? '10:15' : '07:05',
    calendar: ['failed','partial'].includes(mode) ? mode : 'complete'
  };
  const amended = mode === 'amended';
  const offerings = [
    // ID, display name, opens, closes, lists, floor, cap, crore, subscription multiples
    ['aruna','Aruna Grid Systems',8,10,15,324,342,1240,[8.42,6.18,12.45,7.32]],
    ['prism','Prism Harbour Logistics',8,10,15,185,195,685.5,[3.76,4.2,2.14,5.05]],
    ['kaveri','Kaveri Precision Tools',9,13,16,412,435,862,[2.18,2.75,1.94,1.38]],
    ['tulya','Tulya Health Sciences',9,13,16,248,261,1520,[1.35,1.86,1.22,0]],
    ['meridian','Meridian Fibreworks',10,14,17,96,102,430,[0.64,0.97,0.12,0.68]],
    ['aakar','Aakar Ceramics',10,14,17,72,null,305,[null,5,mode === 'decreased' ? 12 : 0,-1]]
  ];
  const active = offerings.map(([id,name,start,end,listing,low,high,size,demand],i) => ({
    id,name:i === 0 && mode === 'long' ? longName : name, start:apr(start),end:apr(end),listing:apr(listing),
    status:end === 10 ? 'Closing today' : 'Open', low,high,size,demand, venues:i===3?'NSE':'NSE, BSE',
    colour:i, unknownSession:i===4, visible:true
  }));
  const later = [
    ['neel',amended?'Neelora Mobility India':'Neelora Mobility',amended?16:13,amended?20:15,amended?23:20,260,274,980],
    ['vanya','Vanya Agro Foods',14,16,21,142,150,560],
    ['oriel','Oriel Water Technologies',16,20,23,385,405,2100],
    ['indus','Indus Valley Textiles',24,28,null,null,318,null]
  ].map(([id,name,start,end,listing,low,high,size],i)=>({
    id,name,start:apr(start),end:apr(end),listing:apr(listing),low,high,size,
    status:'Upcoming',venues:'NSE, BSE',visible:true,colour:[4,1,2,3][i]
  }));
  const exceptions = [
    ['sol-1','Sola Irrigation','Awaiting dates'], ['sol-2','Sola Irrigation','Postponed'],
    ['river','Riverhill Castings','Suspended'], ['niva','Niva Paper Mills','Withdrawn'],
    ['bhumi','Bhumi Cooling','Bidding closed',6,8,13]
  ].map(([id,name,status,start,end,listing],i)=>({
    id,name,status,start:apr(start),end:apr(end),listing:apr(listing),visible:true,colour:i
  }));
  const listings = [
    ['pavan','Pavan Solar Systems','04-10',98,mode==='corrected'?121:120],
    ['tara','Tara Alloy Works','04-09',100,94,'BSE'],
    ['maya','Maya Learning','04-08',100,100],
    ['aero','Aerova Bearings','04-07',0,10],
    ['elan','Elan Packaging','04-06',200,217.75],
    ['nara','Nara Power Controls','04-02',220,205],
    ['hills','Bluehill Hotels','04-01',115,115],
    ['umang','Umang Renewables','03-30',175,210],
    ['cedar','Cedarline Pharma','03-27',328,360],
    ['silver','Silveroak Retail','03-26',420,410],
    ['mira','Mira Fine Chemicals','03-24',78,92],
    ['sundar','Sundar Health Devices','03-23',110,108],
    ['firo','Firo Analytics','03-20',300,300],
    ['valley','Valley Arc Metals','03-18',500,480,'BSE'],
    ['sahil','Sahil Foods','03-16',210,284],
    ['teja','Teja Mills','03-13',98,110],
    ['urban','Urbanlite Systems','03-12',155,164],
    ['cloud','Cloudstone Energy','03-10',200,200.001],
    ['azul','Azul Instruments','03-06',190,146],
    ['plains','Plains Fibre','03-04',530,614],
    ['dhar','Dhar Metals','03-02',233,275],
    ['ash','Ashwin Fluid Systems','02-25',140,152],
    ['rekha','Rekha Office Parks','02-23',210,204],
    ['beacon','Beacon Valley Polymers','02-20',312,375],
    ['suri','Suri Craft Paper','04-10',145,null,'NSE','Awaiting NSE opening price'],
    ['nova','Nova Clay Products','04-10',null,154,'NSE','Awaiting final issue price'],
    ['osian','Osian Transit','04-09',135,null,null,'Exchange unconfirmed'],
    ['jaya','Jaya Fluid Controls','04-08',160,null,'BSE','Awaiting BSE opening price'],
    ['amaltas','Amaltas Steel','04-08',null,null,'NSE','Not available for publication'],
    ['vetri','Vetri Drives','04-07',null,null,'NSE','Verified opening result unavailable']
  ].map(([id,name,date,price,opening,venue='NSE',reason],i)=>{
    if(id==='pavan' && mode==='pending') {opening=null; reason='Awaiting NSE opening price'}
    const gain = reason ? null : opening-price;
    return {
      id,name,listing:'2026-'+date,price,opening,venue,reason,gain,
      pct:gain===null || price===0 ? null : gain/price*100, verified:!reason,
      status:reason?'Bidding closed':'Listed',venues:venue==='NSE'?'NSE, BSE':venue,
      colour:(i+2)%6,visible:id!=='tara',verifiedTime:id==='pavan' && mode==='corrected'?'10:45':'10:10'
    };
  });
  const pavan=listings[0];
  Object.assign(pavan,{start:apr(2),end:apr(7),size:740,low:93,high:98,demand:[14.28,8.6,24,10.1]});
  set.active = ['empty','none'].includes(mode) ? [] : mode==='removed' ? active.slice(1) :
    mode==='partial' ? active.slice(0,2) : active;
  set.upcoming = mode==='none' ? [] : later.sort((a,b)=>a.start.localeCompare(b.start));
  set.exceptions = exceptions;
  set.listings = listings;
  set.all = [...set.active,...set.upcoming,...exceptions,...listings];
  return set;
}

function demandFor(item,set) {
  const settled = item.id==='pavan', special = item.id==='aakar';
  return categories.map((name,i)=>{
    const hidden = set.mode==='withheld' && i===1;
    const tied = set.mode==='tied' && i===1;
    const early = special && i===1;
    const time = settled?'17:04':early && !tied?'10:00':'10:30';
    const value = hidden?null:item.demand?.[i] ?? null;
    const session = !settled && !item.unknownSession && set.today===day;
    return {name,value,hidden,source:exchange,date:settled?item.end:day,time,
      carried:!settled && (early || tied) && value!=null,
      stale:session && time==='10:00' && value!=null, session,
      ingested:tied ? '10:50':null};
  });
}

function milestonesFor(item) {
  if(item.id==='pavan') return [
    [2,'Opening','10:00',[0.12,0.16,0.05,0.08]],
    [2,'Daily close','17:00',[1.16,1.48,0.81,0.93]],
    [6,'Daily close','17:00',null],
    [7,'Daily close · Final','17:00',item.demand]
  ];
  if(item.id==='aruna') return [
    [8,'Opening','10:00',[0.08,0.13,0,0.06]],
    [8,'Daily close','17:00',[1.45,1.87,1.16,1.4]],
    [9,'Daily close','17:00',[4.35,3.85,6.92,3.1]]
  ];
  return [];
}

function statementFor(item) {
  if(item.id!=='aruna' && item.id!=='pavan') return [];
  return [
    ['Total income',item.id==='aruna'?1523.2:763,'FY2026','Consolidated','₹ crore',apr(7)],
    ['Profit after tax',-4.65,'FY2025','Standalone','₹ crore',apr(6)],
    ['Net worth',326.45,'FY2026','Consolidated',null,apr(7)]
  ];
}
