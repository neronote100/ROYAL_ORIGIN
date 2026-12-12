'use strict';
(()=>{
 const e=id=>document.getElementById(id);const PAGE=50;let page=0;
 function validImg(s){try{const u=new URL(s);return u.protocol==='https:'&&['assets.st-note.com','note-cdn.com','images.st-note.com'].includes(u.hostname)&&!u.username&&!u.password}catch{return false}}
 function render(reset=true){
  const d=window.originCatalog;if(!d)return;if(reset)page=0;
  const s=d.debut_stats||{},period=e('debutPeriod').value,q=e('debutQuery').value.trim().toLowerCase();
  const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date()),date=new Date(today+'T00:00:00Z');date.setUTCDate(date.getUTCDate()-6);const cutoff=date.toISOString().slice(0,10);
  const rows=(d.debuts||[]).filter(r=>(period==='all'||(period==='today'?r.date===today:r.date>=cutoff))&&(!q||(r.name+' '+r.title+' '+r.id).toLowerCase().includes(q)));
  rows.sort((a,b)=>(e('debutSort').value==='old'?1:-1)*(a.date+' '+a.time).localeCompare(b.date+' '+b.time)||a.id.localeCompare(b.id));
  const pages=Math.max(1,Math.ceil(rows.length/PAGE));page=Math.max(0,Math.min(page,pages-1));
  const from=page*PAGE,to=Math.min(from+PAGE,rows.length);
  e('debutTotal').textContent=(d.debuts||[]).length;e('debutAdded').textContent=s.added||0;e('debutQueued').textContent=s.queued||0;
  e('debutStats').textContent=(s.updated?'更新 '+s.updated+' ｜ RSS '+(s.rss_ok||0)+'/2 ｜ 調査 '+(s.attempts||0)+'件 ｜ 本日累計 '+(s.daily_attempts||0)+'/12 ｜ 先行投稿除外 '+(s.older_post||0)+'件':'初回取得待ち')+(s.stopped?' ｜ 取得停止':'');
  const out=e('debutResults');out.replaceChildren();e('debutCount').textContent=rows.length? (from+1)+'–'+to+' / '+rows.length+'人':'0人';
  e('debutPage').textContent=(page+1)+' / '+pages;
  for(const id of ['debutPrev','debutPrevTop'])e(id).disabled=page===0;
  for(const id of ['debutMore','debutNextTop'])e(id).disabled=page>=pages-1;
  const counts=new Map();for(const r of rows)counts.set(r.date,(counts.get(r.date)||0)+1);
  let prev='';
  for(const r of rows.slice(from,to)){
   if(r.date!==prev){const head=node('h3','','debut-date');head.append(node('span',r.date.replaceAll('-','/')),node('small',counts.get(r.date)+'人'));out.append(head);prev=r.date}
   const card=node('article','','debut-card'),thumb=link('記事 ↗',r.url);thumb.className='debut-thumb';thumb.setAttribute('aria-label',(r.title||'初投稿記事')+'を読む');
   if(validImg(r.thumbnail)){const img=document.createElement('img');img.loading='lazy';img.decoding='async';img.referrerPolicy='no-referrer';img.alt='';img.src=r.thumbnail;img.onerror=()=>{img.remove();thumb.textContent='記事 ↗'};thumb.replaceChildren(img)}
   const body=node('div','','debut-body'),title=link(r.title||'初投稿記事',r.url);title.className='debut-title';title.title=r.title||'初投稿記事';
   const meta=node('div','','debut-meta'),author=link(r.name||r.id,'https://note.com/'+r.id);author.className='debut-author';author.title=r.name||r.id;
   meta.append(node('span',r.time||'時刻不明','debut-time'),author);body.append(title,meta);
   card.append(body,thumb);out.append(card);
  }
  if(!rows.length)out.append(node('p','該当する新人はまだ確認できていません。','muted'));
 }
 function step(n){page+=n;render(false);e('debutResults').scrollIntoView({block:'start',behavior:'instant'})}
 for(const id of ['debutPeriod','debutQuery','debutSort'])e(id).addEventListener(id==='debutQuery'?'input':'change',()=>render());
 for(const id of ['debutPrev','debutPrevTop'])e(id).onclick=()=>step(-1);
 for(const id of ['debutMore','debutNextTop'])e(id).onclick=()=>step(1);
 document.addEventListener('origin-loaded',()=>render());if(window.originCatalog)render();
})();
