/* CAR_SERVICE R1 | existing reservation read flow only */
(() => {
  'use strict';
  if (!document.getElementById('section-reservations') || !document.getElementById('reservationFrom')) return;
  const $ = id => document.getElementById(id);
  const pad = n => String(n).padStart(2,'0');
  const ymd = d => `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
  function parse(s) { if (!/^\d{4}-\d{2}-\d{2}$/.test(String(s))) return null; const [y,m,d]=s.split('-').map(Number); const v=new Date(y,m-1,d,12); return ymd(v)===s?v:null; }
  const shift = (d,n) => new Date(d.getFullYear(),d.getMonth(),d.getDate()+n,12);
  const today = () => { const p=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Tokyo',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date()); const get=k=>p.find(x=>x.type===k).value; return parse(`${get('year')}-${get('month')}-${get('day')}`); };
  function range(mode,d) { if(mode==='month') return [new Date(d.getFullYear(),d.getMonth(),1,12),new Date(d.getFullYear(),d.getMonth()+1,0,12)]; if(mode==='week'){const a=shift(d,-((d.getDay()+6)%7));return [a,shift(a,6)];}return [d,d]; }
  let serial=0, state={phase:'idle'}, anchor=today(), mode='custom', nodes={};
  function matches(m,a,b) {const [x,y]=range(m,a);return ymd(x)===ymd(a)&&ymd(y)===ymd(b);}
  function setRange(m,d) {
    if(state.phase==='loading')return;
    anchor=d; mode=m; const [a,b]=range(m,d); $('reservationFrom').value=ymd(a); $('reservationTo').value=ymd(b);
    const filter=$('reservationListFilter'); if(filter&&['today','next7'].includes(filter.value))filter.value='active';
    loadReservations();
  }
  function button(text,fn,cls='') {const b=document.createElement('button');b.type='button';b.textContent=text;b.className=cls;b.addEventListener('click',fn);return b;}
  function render(rows) {
    if(!nodes.grid)return;
    const pending=state.phase==='loading';
    nodes.controls.forEach(b=>{b.disabled=pending;});
    nodes.modeBtns.forEach((b,i)=>b.setAttribute('aria-pressed',String(mode===['day','week','month'][i])));
    nodes.grid.replaceChildren();
    if(state.phase!=='ok'){nodes.status.textContent=pending?'入庫予定を取得中…':state.phase==='error'?'取得できませんでした。表示ボタンから再取得してください。':'入庫予定画面を開くと表示されます。';return;}
    const a=parse(state.from), b=parse(state.to);
    if(!a||!b||a>b||$('reservationFrom').value!==state.from||$('reservationTo').value!==state.to){nodes.status.textContent='日付条件を変更しました。「表示」を押してください。';return;}
    const days=[];for(let d=a;d<=b&&days.length<=42;d=shift(d,1))days.push(d);
    const byDay=new Map();for(const r of rows||[]){const s=String(r.reservation_date||'').slice(0,10);if(parse(s))byDay.set(s,(byDay.get(s)||0)+1);}
    nodes.status.textContent=`${state.from} ～ ${state.to} ｜ 表示条件に一致する入庫 ${Array.from(byDay.entries()).filter(([s])=>s>=state.from&&s<=state.to).reduce((n,[,v])=>n+v,0)} 件`;
    if(days.length>42){nodes.status.textContent+='（43日以上は一覧表示。日・週・月で切替）';return;}
    nodes.grid.className='car-r1-grid'+(days.length===1?' car-r1-single':'');
    if(days.length>1){for(const w of ['月','火','水','木','金','土','日']){const el=document.createElement('span');el.className='car-r1-weekday';el.textContent=w;nodes.grid.append(el);}for(let i=0;i<(a.getDay()+6)%7;i++){const blank=document.createElement('span');blank.setAttribute('aria-hidden','true');nodes.grid.append(blank);}}
    for(const d of days){const key=ymd(d), count=byDay.get(key)||0;const cell=button('',()=>setRange('day',d),'car-r1-cell');cell.dataset.date=key;cell.setAttribute('aria-label',`${key} 入庫 ${count}件`);const date=document.createElement('span');date.textContent=`${d.getMonth()+1}/${d.getDate()}`;const num=document.createElement('strong');num.textContent=`${count}件`;cell.append(date,num);if(d.getDay()===6)cell.classList.add('car-r1-sat');if(d.getDay()===0)cell.classList.add('car-r1-sun');if(key===ymd(today()))cell.classList.add('car-r1-today');if(count)cell.classList.add('car-r1-has');if(days.length===1)cell.disabled=true;nodes.grid.append(cell);}
  }
  function refreshMode(from,to){const a=parse(from),b=parse(to);if(!a||!b)return;anchor=a;mode=['day','week','month'].find(m=>matches(m,a,b))||'custom';}
  window.DPROCarCalendar={begin(){state={phase:'loading',id:++serial};render([]);return serial;},current(id){return id===serial;},success(id,from,to){if(id!==serial)return;state={phase:'ok',id,from,to};refreshMode(from,to);},failure(id){if(id!==serial)return;state={phase:'error',id};render([]);},render};
  function step(n){const d=anchor||today();if(mode==='month')setRange('month',new Date(d.getFullYear(),d.getMonth()+n,1,12));else if(mode==='day')setRange('day',shift(d,n));else setRange('week',shift(d,7*n));}
  function init(){
    const panel=document.createElement('div');panel.id='car-r1-calendar';panel.className='card car-r1-calendar';
    const title=document.createElement('h3');title.textContent='入庫カレンダー';
    const controls=document.createElement('div');controls.className='car-r1-controls';
    const modes=['day','week','month'].map((m,i)=>button(['日','週','月'][i],()=>setRange(m,anchor||today()),'car-r1-mode'));
    const prev=button('‹ 前へ',()=>step(-1)), now=button('今日',()=>setRange(mode==='custom'?'day':mode,today())), next=button('次へ ›',()=>step(1));
    controls.append(...modes,prev,now,next);
    const status=document.createElement('p');status.className='car-r1-status';status.setAttribute('role','status');
    const grid=document.createElement('div');grid.className='car-r1-grid';
    const hint=document.createElement('p');hint.className='car-r1-hint';hint.textContent='日付を押すと、その日の入庫一覧を表示します。件数は受付経路・状態の絞り込みに連動します。';
    panel.append(title,controls,status,grid,hint);$('section-reservations').prepend(panel);nodes={grid,status,modeBtns:modes,controls:[...modes,prev,now,next]};render([]);
    for(const id of ['reservationFrom','reservationTo'])$(id).addEventListener('input',()=>{nodes.grid.replaceChildren();nodes.status.textContent='日付条件を変更しました。「表示」を押してください。';});
    const top=document.querySelector('.topbar .top-actions');if(top){const back=button('← 今日やることへ',()=>{switchTab('today');window.scrollTo({top:0,behavior:'smooth'});},'btn btn-slate car-r1-back');back.id='car-r1-back';top.prepend(back);const sync=()=>{back.hidden=$('section-today').classList.contains('active');};sync();new MutationObserver(sync).observe($('section-today'),{attributes:true,attributeFilter:['class']});}
    const kpi=$('kpiShakenKnown')?.closest('.kpi');if(kpi&&!kpi.hasAttribute('onclick')){kpi.classList.add('shortcut-kpi');kpi.setAttribute('role','button');kpi.tabIndex=0;kpi.setAttribute('aria-label','顧客・車両の全一覧で車検時期を確認');const go=()=>openNextCustomerList();kpi.addEventListener('click',go);kpi.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go();}});const hint=document.createElement('em');hint.className='shortcut-hint';hint.textContent='顧客・車両一覧へ（全件）';$('kpiShakenKnown').parentElement.append(hint);}
    const foot=document.querySelector('.sidebar .side-footer');if(foot){const wrap=document.createElement('div');wrap.className='car-r1-guides';foot.append(wrap);const move=()=>{const a=$('dpro-tutorial-launcher'),b=$('dpro-tutorial-guide-center-entry');for(const el of [a,b])if(el&&el.parentElement!==wrap)wrap.append(el);return !!(a&&b);};if(!move()){const ob=new MutationObserver(()=>{if(move())ob.disconnect();});ob.observe(document.body,{childList:true,subtree:true});setTimeout(()=>ob.disconnect(),10000);}}
    if(new URLSearchParams(location.search).get('embed_demo')==='1')document.documentElement.dataset.carR1Demo='1';
  }
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',init,{once:true});else init();
})();
