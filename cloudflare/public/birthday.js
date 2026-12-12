'use strict';
(()=>{
const e=id=>document.getElementById(id),API='',days=[31,29,31,30,31,30,31,31,30,31,30,31];
const dateNow=()=>{const parts=new Intl.DateTimeFormat('en-US',{timeZone:'Asia/Tokyo',month:'numeric',day:'numeric'}).formatToParts(new Date());return [Number(parts.find(p=>p.type==='month').value),Number(parts.find(p=>p.type==='day').value)]};
const valid=(m,d)=>Number.isInteger(m)&&m>=1&&m<=12&&Number.isInteger(d)&&d>=1&&d<=days[m-1];
const validRow=r=>r&&/^[A-Za-z0-9_]{1,64}$/.test(r.id)&&typeof r.name==='string'&&valid(r.month,r.day)&&['town','self'].includes(r.source);
const n=(tag,text='',cls='')=>{const el=document.createElement(tag);el.textContent=text;if(cls)el.className=cls;return el};
let [month,day]=dateNow(),page=0,live=false,counts=new Map(),seq=0,searchTimer;
const key=(m,d)=>m+'-'+d;
function fill(id,count,suffix,selected){const el=e(id);el.replaceChildren();for(let i=1;i<=count;i++){const o=n('option',i+suffix);o.value=i;el.append(o)}el.value=Math.min(count,selected)}
function formDates(m,d,monthId,dayId){fill(monthId,12,'月',m);fill(dayId,days[m-1],'日',d);e(monthId).onchange=()=>fill(dayId,days[Number(e(monthId).value)-1],'日',Number(e(dayId).value)||1)}
fill('monthSelect',12,'月',month);
const initial=new URLSearchParams(location.search),m=Number(initial.get('month')),d=Number(initial.get('day'));if(valid(m,d)){month=m;day=d}
async function req(path,opts={}){const r=await fetch(API+path,{...opts,cache:'no-store',signal:AbortSignal.timeout(opts.method&&opts.method!=='GET'?25000:8000)});const j=await r.json();if(!r.ok){const err=Error(j.error||String(r.status));err.data=j;throw err;}return j}
function buttons(){for(const id of ['registerButton','deleteButton'])e(id).disabled=!live}
function calendar(){e('monthTitle').textContent=month+'月';e('monthSelect').value=month;const cal=e('cal');cal.replaceChildren();for(let d=1;d<=days[month-1];d++){const r=counts.get(key(month,d)),b=n('button',String(d));b.type='button';b.setAttribute('aria-pressed',String(day===d));b.setAttribute('aria-label',month+'月'+d+'日 '+(r?.count||0)+'人');if(r?.count)b.classList.add(r.town?'town':'has');b.append(n('small',r?.count?(r.town?'✿ ':'')+r.count+'人':'—'));b.onclick=()=>select(month,d);cal.append(b)}}
function unavailable(){counts=new Map();e('total').textContent='—';live=false;buttons();e('status').textContent='データベースに接続できません。登録・表示を一時停止しています。再読み込みしてください。'}
async function refresh(){try{const j=await req('/birthdays/calendar');if(j.schema!==1||!Array.isArray(j.days)||!Number.isInteger(j.total)||j.total<0)throw Error('schema');counts=new Map(j.days.filter(r=>valid(r.month,r.day)&&Number.isInteger(r.count)&&r.count>0).map(r=>[key(r.month,r.day),r]));live=true;buttons();e('total').textContent=j.total;e('status').textContent='月日を選ぶと、その日に登録した仲間に出会えます。'}catch{unavailable()}calendar();await render()}
function select(m,d){month=m;day=Math.min(d,days[m-1]);page=0;e('search').value='';const u=new URL(location.href);u.search='';u.searchParams.set('month',month);u.searchParams.set('day',day);history.replaceState(null,'',u);calendar();render()}
function row(r){const el=n('div','','entry'),avatar=n('div',r.source==='town'?'✿':'◯','avatar'+(r.source==='town'?' town-avatar':'')),body=n('div'),a=n('a',r.name||r.id);a.href='https://note.com/'+r.id;a.target='_blank';a.rel='noopener noreferrer';body.append(a,n('small','@'+r.id+' · '+(r.source==='town'?'初期登録':'自己申告登録')));if(typeof r.article_url==='string'&&/^https:\/\/note\.com\/[A-Za-z0-9_]+\/n\/n[a-f0-9]+$/.test(r.article_url)){const article=n('a','デビュー記事を読む ↗');article.href=r.article_url;article.target='_blank';article.rel='noopener noreferrer';body.append(article)}el.append(avatar,body);return el}
async function render(){const token=++seq,m=month,d=day,p=page,q=e('search').value.trim().toLowerCase();e('resultTitle').textContent='🎂 '+m+'月'+d+'日生まれ';const out=e('results');out.replaceChildren(n('p','読み込み中…','muted'));let rows,total;
 if(live){try{const j=await req('/birthdays?'+new URLSearchParams({month:m,day:d,page:p,q}));if(j.schema!==1||!Array.isArray(j.records)||!Number.isInteger(j.total))throw Error('schema');rows=j.records.filter(validRow);total=j.total}catch{if(token!==seq)return;out.replaceChildren(n('p','読み込みに失敗しました。再読み込みしてください。','muted'));return}}
 else{if(token!==seq)return;out.replaceChildren(n('p','現在データを表示できません。','muted'));e('resultCount').textContent='—';e('pageInfo').textContent='—';e('prevPage').disabled=e('nextPage').disabled=true;return}
 if(token!==seq)return;const last=Math.max(0,Math.ceil(total/50)-1);if(p>last){page=last;return render()}out.replaceChildren(...rows.map(row));if(!rows.length)out.append(n('p','まだこの日の登録はありません。','muted'));e('resultCount').textContent=total+'人';e('pageInfo').textContent=(p+1)+' / '+(last+1);e('prevPage').disabled=p===0;e('nextPage').disabled=p>=last;
}
e('prev').onclick=()=>select(month===1?12:month-1,day);e('next').onclick=()=>select(month===12?1:month+1,day);e('today').onclick=()=>select(...dateNow());e('monthSelect').onchange=()=>select(Number(e('monthSelect').value),1);e('prevPage').onclick=()=>{page--;render()};e('nextPage').onclick=()=>{page++;render()};e('search').oninput=()=>{page=0;clearTimeout(searchTimer);searchTimer=setTimeout(render,200)};e('join').onclick=()=>{e('registration').scrollIntoView({behavior:'smooth'});e('profile').focus()};
const errors={creator_url:'クリエイターページでは登録できません。記事を開いて、その記事のURL（/n/ から始まる記事部分を含むURL）をコピーしてください。',invalid_article_url:'noteの公開記事URLを入力してください。例：https://note.com/your_id/n/nabcdef123456',article_not_found:'記事が見つかりません。削除されているか、非公開になっている可能性があります。',article_redirect:'記事のURLが変更されているか、公開記事に直接アクセスできません。記事を開き直してURLをコピーしてください。',already_registered:'既に登録されています。再度お試しください。',article_conflict:'この記事は別のnote IDで登録済みです。',registration_changed:'登録内容が変更されました。もう一度お試しください。',confirm_replace:'既存登録を確認してください。',invalid_input:'公開note記事のURLを確認してください。',invalid_date:'月日を確認してください。',daily_limit:'本日の新規登録上限に達しました。翌日以降にお試しください。',invalid_code_or_town:'削除用コードが一致しません。登録し直すと新しいコードが発行されます。',invalid_code:'削除用コードを確認してください。',note_paused:'noteへの照会を一時停止しています。後ほどお試しください。',lookup_limit:'本日の記事照会上限に達しました。翌日以降にお試しください。',article_unavailable:'公開記事を取得できませんでした。URLを確認してください。',date_unavailable:'投稿日を確認できませんでした。公開記事を選んでください。'};
const fail=err=>errors[err.message]||'処理できませんでした。時間をおいて再度お試しください。';
e('registerForm').onsubmit=async ev=>{ev.preventDefault();if(!live||!e('consent').checked)return;
 e('registerButton').disabled=true;e('registerMessage').textContent='登録中…';
 const article_url=e('profile').value.trim();
 try{const u=new URL(article_url);if(u.protocol==='https:'&&u.hostname==='note.com'&&!u.port&&!u.username&&!u.password&&/^\/[A-Za-z0-9_]{1,64}\/?$/.test(u.pathname)){e('registerMessage').textContent=errors.creator_url;buttons();return}if(u.protocol!=='https:'||u.hostname!=='note.com'||u.port||u.username||u.password||!/^\/[A-Za-z0-9_]{1,64}\/n\/n[a-f0-9]{6,64}\/?$/.test(u.pathname))throw Error('invalid_article_url')}catch{e('registerMessage').textContent=errors.invalid_article_url;buttons();return}
 const post=extra=>req('/birthdays',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({article_url,consent:true,...extra})});
 try{let r;try{r=await post({})}catch(err){
   if(err.message!=='confirm_replace'||!err.data?.current)throw err;
   const c=err.data.current;
   if(!confirm(c.name+' さんは '+c.month+'月'+c.day+'日 で登録済みです。ご自身のアカウントであることを確認のうえ、新しい記事に変更しますか？')){e('registerMessage').textContent='変更をキャンセルしました。';return}
   r=await post({replace:true,previous_article_url:c.article_url});
 }
 e('registerMessage').textContent=r.month+'月'+r.day+'日で'+(r.replaced?'変更':'登録')+'しました。お誕生日の仲間を見てみよう！';
 e('manageCode').value=r.manage_code;e('codeBox').hidden=false;e('manageId').value=r.id;e('token').value=r.manage_code;select(r.month,r.day);await refresh()
 }catch(err){e('registerMessage').textContent=fail(err)}finally{buttons()}
};
e('copyCode').onclick=async()=>{try{await navigator.clipboard.writeText(e('manageCode').value);e('registerMessage').textContent='削除用コードをコピーしました。'}catch{e('manageCode').select();e('registerMessage').textContent='削除用コードを選択しました。コピーして保管してください。'}};
async function remove(){if(!live)return;const id=e('manageId').value.trim(),token=e('token').value.trim();if(!/^[A-Za-z0-9_]{1,64}$/.test(id)||!/^[a-f0-9]{64}$/.test(token)){e('manageMessage').textContent='note IDと削除用コードを確認してください。';return}e('deleteButton').disabled=true;try{await req('/birthdays/'+encodeURIComponent(id),{method:'DELETE',headers:{'Authorization':'Bearer '+token}});e('manageMessage').textContent='削除しました。';e('token').value='';e('manageCode').value='';e('codeBox').hidden=true;await refresh()}catch(err){e('manageMessage').textContent=fail(err)}finally{buttons()}}
e('manageForm').onsubmit=ev=>{ev.preventDefault()};e('deleteButton').onclick=()=>{if(confirm('登録を削除しますか？'))remove()};
(async()=>{buttons();calendar();await refresh()})();
})();
