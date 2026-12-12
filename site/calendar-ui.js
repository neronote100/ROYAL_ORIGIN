'use strict';
(()=>{
 const e=id=>document.getElementById(id),PAGE=50;
 const today=()=>new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date());
 const date=s=>new Date(s+'T00:00:00Z'),iso=d=>d.toISOString().slice(0,10),shift=(s,n)=>{const d=date(s);d.setUTCDate(d.getUTCDate()+n);return iso(d)};
 const validDay=s=>typeof s==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(s)&&!isNaN(date(s))&&iso(date(s))===s;
 const node=(tag,text='',cls='')=>{const x=document.createElement(tag);x.textContent=text;if(cls)x.className=cls;return x};
 const link=(text,url,cls='')=>{const a=node('a',text,cls);if(typeof url==='string'&&/^https:\/\/note\.com\/[A-Za-z0-9_]+(?:\/n\/n[a-f0-9]+)?$/.test(url)){a.href=url;a.target='_blank';a.rel='noopener noreferrer'}return a};
 const imgOK=s=>{try{const u=new URL(s);return u.protocol==='https:'&&['assets.st-note.com','images.st-note.com','note-cdn.com'].includes(u.hostname)&&!u.username&&!u.password}catch{return false}};
 let all=[],members=[],filtered=[],byDate=new Map(),selected=today(),mode='day',month=selected.slice(0,7),page=0,ready=false;
 function calendar(){
  const box=e('cal');box.replaceChildren();e('calmonth').value=month;
  const first=date(month+'-01'),days=new Date(Date.UTC(first.getUTCFullYear(),first.getUTCMonth()+1,0)).getUTCDate();
  for(const w of ['日','月','火','水','木','金','土'])box.append(node('span',w,'weekday'));
  for(let i=0;i<first.getUTCDay();i++)box.append(node('span'));
  for(let i=1;i<=days;i++){
   const day=month+'-'+String(i).padStart(2,'0'),rows=byDate.get(day)||[],royal=rows.some(r=>r.royal),b=node('button',String(i));
   if(rows.length)b.classList.add(royal?'royal':'has');if(day===today())b.classList.add('is-today');
   b.setAttribute('aria-pressed',String(mode==='day'&&selected===day));b.setAttribute('aria-label',day+' '+rows.length+'人'+(royal?' 城下町メンバーあり':''));
   if(rows.length)b.append(node('small',(royal?'♛ ':'')+rows.length+'人'));else b.append(node('small','—'));
   b.onclick=()=>selectDay(day,true);box.append(b);
  }
 }
 function row(r){
  const c=node('article','','entry'),body=node('div','','entry-body'),title=link(r.title||r.name+'の初投稿記事',r.url,'entry-title');title.title=r.title||r.name;
  const meta=node('div','','entry-meta'),author=link((r.royal?'♛ ':'')+(r.name||r.id),'https://note.com/'+r.id);if(r.royal)author.classList.add('crown');
  meta.append(node('span',r.time||'時刻不明'),author);
  if(e('sort').value==='followers')meta.append(node('span',Number.isInteger(r.followers)?r.followers.toLocaleString('ja-JP')+'人':'人数未取得'));
  body.append(title,meta);
  const thumb=link('記事 ↗',r.url,'entry-thumb');thumb.setAttribute('aria-label',(r.title||r.name)+'を読む');
  if(imgOK(r.thumbnail)){const img=document.createElement('img');img.src=r.thumbnail;img.alt='';img.loading='lazy';img.decoding='async';img.referrerPolicy='no-referrer';img.onerror=()=>thumb.replaceChildren(document.createTextNode('記事 ↗'));thumb.replaceChildren(img)}
  c.append(body,thumb);return c;
 }
 function render(reset=true){
  if(!ready)return;if(reset)page=0;
  const q=e('q').value.trim().toLowerCase(),sort=e('sort').value;
  const scope=all.filter(r=>mode==='day'?r.date===selected:mode==='recent'?r.date>=shift(today(),-6)&&r.date<=today():true);
  filtered=scope.filter(r=>!q||[r.name,r.id,r.title].join(' ').toLowerCase().includes(q));
  const stamp=r=>r.published_at||r.date+'T'+(r.time||'00:00')+':00+09:00';
  filtered.sort((a,b)=>sort==='followers'?(Number.isInteger(b.followers)?b.followers:-1)-(Number.isInteger(a.followers)?a.followers:-1)||stamp(b).localeCompare(stamp(a)):(sort==='old'?1:-1)*stamp(a).localeCompare(stamp(b))||a.id.localeCompare(b.id));
  const n=Math.max(1,Math.ceil(filtered.length/PAGE));page=Math.max(0,Math.min(page,n-1));const from=page*PAGE,to=Math.min(from+PAGE,filtered.length);
  e('resultTitle').textContent=mode==='day'?selected.replaceAll('-','/')+' のデビュー':mode==='recent'?'直近7日のデビュー':'すべてのデビュー';
  e('resultCount').textContent=scope.length+'人 ｜ 城下町 '+scope.filter(r=>r.royal).length+'人';
  e('rangeLabel').textContent=filtered.length?(from+1)+'–'+to+' / '+filtered.length+'人':'0人';e('pageLabel').textContent=(page+1)+' / '+n;
  for(const id of ['prevPage','prevPageTop'])e(id).disabled=page===0;for(const id of ['nextPage','nextPageTop'])e(id).disabled=page>=n-1;
  e('all').setAttribute('aria-pressed',String(mode==='all'));e('recent').setAttribute('aria-pressed',String(mode==='recent'));
  const out=e('results');out.replaceChildren();let last='';
  for(const r of filtered.slice(from,to)){if(mode!=='day'&&sort!=='followers'&&r.date!==last){out.append(node('div',r.date.replaceAll('-','/'),'group'));last=r.date}out.append(row(r))}
  if(!filtered.length)out.append(node('p',scope.length?'条件に合う記事がありません。':'この日の登録はまだありません。','empty'));
 }
 function persist(){const u=new URL(location.href);u.searchParams.delete('member');u.searchParams.delete('from');u.searchParams.delete('to');if(mode==='day')u.searchParams.set('date',selected);else u.searchParams.delete('date');u.searchParams.set('view',mode);history.replaceState(null,'',u)}
 function selectDay(s,scroll=false){if(!validDay(s))return;selected=s;mode='day';month=s.slice(0,7);e('syncMember').value='';e('q').value='';calendar();render();persist();if(scroll&&matchMedia('(max-width:720px)').matches)e('debut').scrollIntoView({block:'start',behavior:'smooth'})}
 function selectMode(m){mode=m;e('syncMember').value='';e('q').value='';calendar();render();persist()}
 function step(n){page+=n;render(false);e('debut').scrollIntoView({block:'start',behavior:'instant'})}
 e('calmonth').onchange=()=>{if(/^\d{4}-\d{2}$/.test(e('calmonth').value)){month=e('calmonth').value;calendar()}};
 for(const [id,n] of [['prev',-1],['next',1]])e(id).onclick=()=>{const d=date(month+'-01');d.setUTCMonth(d.getUTCMonth()+n);month=iso(d).slice(0,7);calendar()};
 e('today').onclick=()=>selectDay(today());e('recent').onclick=()=>selectMode('recent');e('all').onclick=()=>selectMode('all');
 e('syncMember').onchange=()=>{const r=members.find(x=>x.id===e('syncMember').value);if(r){selectDay(r.date,true);e('syncMember').value=r.id}};
 e('q').oninput=()=>render();e('sort').onchange=()=>render();
 for(const id of ['prevPage','prevPageTop'])e(id).onclick=()=>step(-1);for(const id of ['nextPage','nextPageTop'])e(id).onclick=()=>step(1);
 e('csv').onclick=()=>{const esc=s=>'"'+String(s??'').replace(/^[=+@\-\t\r]/,"'$&").replace(/"/g,'""')+'"',csv='\ufeff'+[['date','id','name','status','title','url'],...filtered.map(r=>[r.date,r.id,r.name,r.status,r.title||'',r.url])].map(r=>r.map(esc).join(',')).join('\r\n');const a=document.createElement('a'),u=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));a.href=u;a.download='royal-origin.csv';a.click();setTimeout(()=>URL.revokeObjectURL(u),500)};
 async function load(){
  for(const [url,label] of [['https://royal-origin-api.nero-prince.workers.dev/catalog','Cloudflare'],['./data/catalog.json','GitHub Pages']]){
   const ctrl=new AbortController(),timer=setTimeout(()=>ctrl.abort(),6000);
   try{const r=await fetch(url,{signal:ctrl.signal,cache:'no-cache'});if(!r.ok)throw Error(r.status);const d=await r.json();if(d.scope!=='members_20261212_v2'||d.debut_schema!==1||!Array.isArray(d.records)||!Array.isArray(d.debuts)||!Array.isArray(d.sync_candidates))throw Error('catalog schema');return [d,label]}catch{}finally{clearTimeout(timer)}
  }throw Error('catalog unavailable');
 }
 (async()=>{try{
  const [d,source]=await load();window.originCatalog=d;window.originSource=source;
  members=d.records.slice().sort((a,b)=>a.name.localeCompare(b.name,'ja'));
  const map=new Map();for(const r of [...d.debuts,...d.sync_candidates,...d.records])if(validDay(r.date)&&typeof r.id==='string')map.set(r.id,{...map.get(r.id),...r});all=[...map.values()];
  for(const r of all){if(!byDate.has(r.date))byDate.set(r.date,[]);byDate.get(r.date).push(r)}
  e('memberTotal').textContent=d.records.length;e('debutTotal').textContent=d.debuts.length;e('syncTotal').textContent=d.sync_candidates.length;
  for(const r of members){const o=node('option',r.name+' ｜ '+r.date);o.value=r.id;e('syncMember').append(o);const b=node('button','♛ '+r.name,'member');b.append(node('small',r.date));b.onclick=()=>selectDay(r.date,true);e('memberList').append(b)}
  const p=new URLSearchParams(location.search),anchor=members.find(r=>r.id===p.get('member')),requested=anchor?.date||p.get('date')||p.get('from');
  if(validDay(requested)){selected=requested;month=selected.slice(0,7)}else if(['recent','all'].includes(p.get('view')))mode=p.get('view');
  e('health').textContent='データ取得元：'+source+' ｜ '+(d.updated||'');
  const s=d.debut_stats||{},feed=s.feed_ranges?.['はじめてのnote'],held=s.held||0;
  const status=['新人候補 '+d.debuts.length+'人','検証待ち '+Math.max(0,(s.queued||0)-held)+'件','保留 '+held+'件','検証 '+(s.daily_attempts||0)+'/'+(s.daily_limit||12)+'件','更新 '+(s.updated||'未実行')];
  if(s.stopped||d.daily?.stopped)status.push('収集停止中');
  else if(s.capture_failed)status.push('一覧の取得失敗・前回の結果を保持');
  else if(feed){
   status.push((feed.source==='contest_new'?'お題の新着一覧 ':'タグRSS ')+feed.count+'件');
   if(Number.isInteger(feed.overlap))status.push('前回と重複 '+feed.overlap+'件');
   if(feed.possible_gap)status.push('取得漏れの可能性あり');
  }
  if(s.contest_suspended)status.push('新着一覧の取得を休止・以降はタグRSSを使用');
  e('debutStats').textContent=status.join(' ｜ ');
  ready=true;calendar();render();if(anchor)e('syncMember').value=anchor.id;
 }catch{e('resultTitle').textContent='データ取得エラー';e('health').textContent='再読み込みしてください。'}})();
})();
