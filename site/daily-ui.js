'use strict';
(()=>{
 const e=id=>document.getElementById(id);
 function showMembers(){
  const d=window.originCatalog;if(!d)return;
  const list=d.royal_members||[],by=new Map((d.records||[]).map(r=>[r.id,r]));
  const found=list.filter(m=>by.has(m.id)).length,checked=(d.daily?.member_checked||[]).length;
  e('memberSummary').textContent='登録 '+list.length+'アカウント ｜ 初回投稿日登録 '+found+' ｜ RSS確認済 '+checked;
  const box=e('memberList');box.replaceChildren();
  for(const m of list){const r=by.get(m.id);const c=node('article','','card');c.append(link('👑 '+m.name,'https://note.com/'+m.id),node('p',r?'登録日付：'+r.date:'初投稿日：未確定','muted'));if(r){c.append(link(r.title||'根拠記事',r.url));if(r.evidence)c.append(node('small',r.evidence))}else if(m.observed_date){c.append(node('small','参考日（観測） '+m.observed_date));if(m.observed_url)c.append(node('p',''),link('観測記事',m.observed_url))}if(m.start_month){c.append(node('p','開始月（本人申告） '+m.start_month),link('開始月の根拠',m.start_month_url))}if(m.research_note)c.append(node('small',m.research_note));box.append(c)}
 }
 async function status(){
  try{
   let r=await fetch('https://api.github.com/repos/neronote100/ROYAL_ORIGIN/actions/workflows/origin.yml/runs?per_page=1',{cache:'no-store'});if(!r.ok)throw Error(r.status);
   let run=(await r.json()).workflow_runs?.[0];if(!run)throw Error('no run');
   if(run.status==='completed'){e('jobBar').value=run.conclusion==='success'?100:0;e('jobStatus').textContent=run.conclusion==='success'?'100% ｜ 日次処理・公開完了':'処理終了：'+run.conclusion;e('jobDetail').textContent=(window.originCatalog?.note||'')+' ｜ '+new Date(run.updated_at).toLocaleString('ja-JP');return}
   let jobs=await fetch(run.jobs_url,{cache:'no-store'});if(!jobs.ok)throw Error(jobs.status);let j=(await jobs.json()).jobs||[];
   let s=j.find(x=>x.name==='update')?.steps||[],done=name=>s.find(x=>x.name===name)?.conclusion==='success',active=name=>s.find(x=>x.name===name)?.status==='in_progress';
   let pct=done('Run actions/upload-pages-artifact@v3')?90:done('Save catalog')?80:done('Daily bounded collection')?65:active('Daily bounded collection')?25:done('Test')?10:0;
   e('jobBar').value=pct;e('jobStatus').textContent=pct+'% ｜ '+(pct>=90?'サイト公開中':pct>=80?'保存済み':pct>=65?'収集完了':pct>=25?'候補収集・検証中':'起動待ち・準備中');e('jobDetail').textContent='実際のGitHub Actions工程に基づく進捗です。';
  }catch(err){e('jobStatus').textContent='状態取得不可';e('jobDetail').textContent='GitHub APIの制限または通信エラー。実行ログをご確認ください。'}
 }
 e('memberToggle').onclick=()=>{let b=e('memberList');b.hidden=!b.hidden;e('memberToggle').textContent=b.hidden?'一覧を開く':'一覧を閉じる'};
 e('liveSearch').onclick=()=>{let u=new URL(location.href);for(let k of ['from','to','q','status','sort','royalFilter'])u.searchParams.set(k,e(k).value);location.href=u.href};
 e('refreshProgress').onclick=status;
 document.addEventListener('origin-loaded',showMembers);if(window.originCatalog)showMembers();status();setInterval(status,60000);
})();
