'use strict';
(()=>{
const e=id=>document.getElementById(id);
const sort=(a,b)=>(Number.isInteger(b.followers)?b.followers:-1)-(Number.isInteger(a.followers)?a.followers:-1)||a.name.localeCompare(b.name,'ja');
function draw(){
 const d=window.originCatalog;if(!d)return;
 const anchor=(d.records||[]).find(r=>r.id===e('syncMember').value);
 const out=e('syncResults');out.replaceChildren();
 if(!anchor){e('syncSummary').textContent='メンバーを選んでください。';return}
 const royal=d.records.filter(r=>r.date===anchor.date&&r.id!==anchor.id);
 const peers=(d.sync_candidates||[]).filter(r=>r.date===anchor.date).sort(sort);
 e('syncSummary').textContent=anchor.name+'｜'+anchor.date+'｜城下町同期 '+royal.length+'人・外部候補 '+peers.length+'人';
 for(const r of [...royal,...peers]){
  const card=node('article','','card');
  card.append(link((r.royal?'👑 ':'')+r.name,'https://note.com/'+r.id),node('p',r.royal?'城下町メンバー':Number.isInteger(r.followers)?r.followers.toLocaleString('ja-JP')+' フォロワー':'フォロワー数未取得','tag'),node('small',r.followers_at?'取得日 '+r.followers_at:r.royal?'同日登録':'初投稿候補'),node('p',''),link(r.title||'根拠記事 ↗',r.url));
  out.append(card);
 }
 if(!royal.length&&!peers.length)out.append(node('p','まだ同期候補が見つかっていません。','muted'));
}
function init(){
 const d=window.originCatalog;if(!d)return;
 const s=d.sync_stats||{},select=e('syncMember');select.replaceChildren();
 for(const r of (d.records||[]).slice().sort((a,b)=>a.name.localeCompare(b.name,'ja'))){
  const o=node('option','👑 '+r.name+' ｜ '+r.date);o.value=r.id;select.append(o);
 }
 const selected=new URLSearchParams(location.search).get('member')||'nero_notelover';
 select.value=selected;if(!select.value)select.selectedIndex=0;
 e('syncStats').textContent='対象日 '+(s.target_days||0)+'日 ｜ 候補あり '+(s.found_days||0)+'日 ｜ 外部候補 '+(s.candidates||0)+'人 ｜ フォロワー数取得済 '+(s.ranked||0)+'人 ｜ 検証待ち '+(s.queued||0)+'件 ｜ '+(s.api_enabled?'検索API有効':'検索API未接続（既存候補とRSSのみ）')+(s.updated?' ｜ 更新 '+s.updated:'');
 select.onchange=()=>{const url=new URL(location.href);url.searchParams.set('member',select.value);history.replaceState(null,'',url);draw()};
 draw();
}
document.addEventListener('origin-loaded',init);if(window.originCatalog)init();
})();
