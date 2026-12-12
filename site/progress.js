'use strict';
(() => {
 const el=id=>document.getElementById(id), api='https://api.github.com/repos/neronote100/ROYAL_ORIGIN', repo='https://github.com/neronote100/ROYAL_ORIGIN';
 let job=null, interval=null, busy=false, tries=0;
 const stages=[[10,'受付・対象日確認'],[25,'RSS・検索候補を収集'],[65,'候補の照合・重複排除'],[80,'データ保存'],[90,'サイト公開処理'],[100,'処理終了']];
 function show(p,state,detail){el('jobBar').value=p;el('jobStatus').textContent=p+'% ｜ '+state;el('jobDetail').textContent=detail;const box=el('jobSteps');box.replaceChildren();for(const [n,label] of stages){let x=document.createElement('div');x.textContent=(p>=n?'✓ ':'○ ')+label;box.append(x)}}
 function save(){try{localStorage.setItem('royal-origin-job',JSON.stringify(job))}catch{}}
 function stop(){if(interval)clearInterval(interval);interval=null}
 async function get(path){let r=await fetch(api+path,{headers:{Accept:'application/vnd.github+json'},cache:'no-cache'});if(!r.ok)throw Error('GitHub API HTTP '+r.status);return r.json()}
 async function reloadCatalog(){try{let r=await fetch('./data/catalog.json?refresh='+Date.now(),{cache:'no-store'});if(!r.ok)throw Error();let d=await r.json();all=d.records||[];counts.clear();for(const row of all)counts.set(row.date,(counts.get(row.date)||0)+1);el('total').textContent=all.length;el('confirmed').textContent=all.filter(r=>r.status!=='candidate').length;el('days').textContent=counts.size;el('updated').textContent=d.updated||'未実行';el('health').textContent=d.note||'';el('history').replaceChildren();for(const h of (d.history||[]).slice(0,10))el('history').append(node('p',h.at+'｜追加 '+h.added+'件｜'+h.status));calendar();apply()}catch{el('jobDetail').textContent+=' / 最新データの読み込みに失敗。ページを再読み込みしてください。'}}
 async function poll(){if(!job||busy)return;busy=true;try{let issue;if(job.number){issue=await get('/issues/'+job.number)}else{let issues=await get('/issues?state=all&sort=created&direction=desc&per_page=50');issue=issues.find(i=>i.title===job.title&&!i.pull_request);if(!issue){show(0,'送信待ち','GitHubで Submit new issue を押してください。送信後、自動で進捗を取得します。');return}job.number=issue.number;save()}
 let a=el('jobIssue');a.href=repo+'/issues/'+issue.number;a.hidden=false;
 let comments=await get('/issues/'+issue.number+'/comments?per_page=100');let last=null;for(const c of comments){if(c.user?.login!=='github-actions[bot]')continue;let m=c.body.match(/<!-- ROYAL_ORIGIN_PROGRESS (\d{1,3}) (running|success|limited|failed|rejected) -->\s*([^\n]*)/);if(m)last={p:Number(m[1]),state:m[2],detail:m[3]}}
 if(!last){show(0,'受付済み・起動待ち','依頼 #'+issue.number+'。GitHub Actionsの起動待ちです。');if(issue.state==='closed'){show(0,'依頼終了','依頼は閉じられました。');stop()}return}
 let labels={running:'処理中',success:'完了',limited:'限定的な調査で終了',failed:'処理失敗',rejected:'受付制限'};
 show(last.p,labels[last.state],last.detail);if(last.state!=='running'){stop();if(last.state==='success'||last.state==='limited')await reloadCatalog()}
 }catch(e){el('jobDetail').textContent='進捗の取得に失敗: '+e.message+'。更新ボタンで再取得できます。';stop()}finally{busy=false;if(++tries>=24){stop();el('jobDetail').textContent+=' ｜ 自動確認終了。更新ボタンで再開できます。'}}}
 function watch(){stop();tries=0;poll();interval=setInterval(poll,25000)}
 function start(){let f=el('from').value,t=el('to').value||f;if(!f||!t||f>t||t>today()||(date(t)-date(f))/86400000>2){el('msg').textContent='新規発掘は未来日を除く連続3日以内を選択してください。';return}range(f,t);const id=crypto.randomUUID().slice(0,8);job={title:'[ORIGIN] '+f+' '+t+' '+id};save();el('jobIssue').hidden=true;show(0,'送信待ち','GitHubで依頼を送信すると処理を開始します。');let u=new URL(repo+'/issues/new');u.searchParams.set('title',job.title);u.searchParams.set('body','ROYAL ORIGIN 新規発掘依頼\n\n対象期間: '+f+' 〜 '+t+'\n\n公開情報の候補検索です。個人情報は記載しないでください。');let w=window.open(u.href,'_blank');if(w)w.opener=null;else{el('jobIssue').href=u.href;el('jobIssue').hidden=false}el('progressPanel').scrollIntoView({behavior:'smooth',block:'start'});watch()}
 el('liveSearch').onclick=start;el('request').onclick=start;el('refreshProgress').onclick=()=>{if(job)watch();else el('jobStatus').textContent='まだ調査依頼がありません。'};
 try{let j=JSON.parse(localStorage.getItem('royal-origin-job')||'null');if(j&&/^\[ORIGIN\] \d{4}-\d{2}-\d{2} \d{4}-\d{2}-\d{2} [a-f0-9]{8}$/.test(j.title)){job=j;watch()}}catch{}
})();
