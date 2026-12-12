'use strict';
(()=>{
 const e=id=>document.getElementById(id);let limit=24;
 function validImg(s){try{const u=new URL(s);return u.protocol==='https:'&&['assets.st-note.com','note-cdn.com','images.st-note.com'].includes(u.hostname)&&!u.username&&!u.password}catch{return false}}
 function render(reset=true){
  const d=window.originCatalog;if(!d)return;if(reset)limit=24;
  const s=d.debut_stats||{},period=e('debutPeriod').value,q=e('debutQuery').value.trim().toLowerCase();
  const today=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Tokyo'}).format(new Date()),date=new Date(today+'T00:00:00Z');date.setUTCDate(date.getUTCDate()-6);const cutoff=date.toISOString().slice(0,10);
  let rows=(d.debuts||[]).filter(r=>(period==='all'||(period==='today'?r.date===today:r.date>=cutoff))&&(!q||(r.name+' '+r.title+' '+r.id).toLowerCase().includes(q)));
  rows.sort((a,b)=>(e('debutSort').value==='old'?1:-1)*(a.date+' '+a.time).localeCompare(b.date+' '+b.time));
  e('debutTotal').textContent=(d.debuts||[]).length;e('debutAdded').textContent=s.added||0;e('debutQueued').textContent=s.queued||0;
  e('debutStats').textContent=(s.updated?'更新 '+s.updated+' ｜ RSS '+(s.rss_ok||0)+'/2 ｜ 調査 '+(s.attempts||0)+'件 ｜ 本日累計 '+(s.daily_attempts||0)+'/12 ｜ 先行投稿除外 '+(s.older_post||0)+'件':'初回取得待ち')+(s.stopped?' ｜ 取得停止':'');
  const out=e('debutResults');out.replaceChildren();e('debutCount').textContent=rows.length+'件';
  for(const r of rows.slice(0,limit)){
   const card=node('article','','debut-card'),thumb=link('記事を見る ↗',r.url);thumb.className='debut-thumb';
   if(validImg(r.thumbnail)){const img=document.createElement('img');img.loading='lazy';img.referrerPolicy='no-referrer';img.alt='';img.src=r.thumbnail;img.onerror=()=>{img.remove();thumb.textContent='記事を見る ↗'};thumb.replaceChildren(img)}
   const body=node('div','','debut-body'),title=link(r.title||'初投稿記事',r.url);title.className='debut-title';
   body.append(node('small',r.date+' '+r.time,'muted'),title,node('p',''),link(r.name||r.id,'https://note.com/'+r.id),node('small','初投稿有力候補｜公開RSS 1件','muted'),node('small',(r.tags||[]).map(t=>'#'+t).join(' '),'muted'));
   card.append(thumb,body);out.append(card);
  }
  if(!rows.length)out.append(node('p','該当する新人はまだ確認できていません。','muted'));e('debutMore').hidden=rows.length<=limit;
 }
 for(const id of ['debutPeriod','debutQuery','debutSort'])e(id).addEventListener(id==='debutQuery'?'input':'change',()=>render());
 e('debutMore').onclick=()=>{limit+=24;render(false)};
 document.addEventListener('origin-loaded',()=>render());if(window.originCatalog)render();
})();
