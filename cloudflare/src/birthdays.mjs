import {parseArticle,articleInputError,lookup} from './article.mjs';
const MAX_DAYS=[31,29,31,30,31,30,31,31,30,31,30,31];
const valid=(m,d)=>Number.isInteger(m)&&m>=1&&m<=12&&Number.isInteger(d)&&d>=1&&d<=MAX_DAYS[m-1];
const idOf=s=>typeof s==='string'&&/^[A-Za-z0-9_]{1,64}$/.test(s)?s.toLowerCase():null;
function profile(s){if(typeof s!=='string'||s.length>200)return null;try{const u=new URL(s.trim());if(u.protocol!=='https:'||u.hostname!=='note.com'||u.port||u.username||u.password||u.search||u.hash)return null;return idOf(u.pathname.replace(/^\/|\/$/g,''));}catch{return null}}
const hex=arr=>Array.from(new Uint8Array(arr),b=>b.toString(16).padStart(2,'0')).join('');
const digest=async s=>hex(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(s)));
const code=()=>hex(crypto.getRandomValues(new Uint8Array(32)));
async function input(req){
 if(!/^application\/json(?:;|$)/i.test(req.headers.get('Content-Type')||''))throw Error('invalid_json');
 if(Number(req.headers.get('Content-Length')||0)>2048||!req.body)throw Error('invalid_json');
 const reader=req.body.getReader(),chunks=[];let size=0;
 while(true){const {done,value}=await reader.read();if(done)break;size+=value.length;if(size>2048){await reader.cancel();throw Error('invalid_json')}chunks.push(value)}
 const bytes=new Uint8Array(size);let pos=0;for(const c of chunks){bytes.set(c,pos);pos+=c.length}
 const obj=JSON.parse(new TextDecoder().decode(bytes));if(!obj||typeof obj!=='object'||Array.isArray(obj))throw Error('invalid_json');return obj;
}
const publicFields='id,name,month,day,source,article_url';
const lookupError=(e,json)=>json({error:['note_paused','lookup_limit','article_unavailable','date_unavailable','article_not_found','article_redirect'].includes(e.message)?e.message:'article_unavailable'},e.message==='lookup_limit'?429:e.message==='note_paused'?503:422);
export function createWorker(resolveArticle=lookup){return {async fetch(req,env){
 const url=new URL(req.url),path=url.pathname;
 const origin=req.headers.get('Origin'),allowed=origin===url.origin;
 if((req.method==='GET'||req.method==='HEAD')&&['/','/index.html','/birthday.js','/install.js','/sw.js','/manifest.webmanifest','/icon-192.png','/icon-512.png','/icon-maskable.png','/apple-touch-icon.png','/ogp-v1.png','/logo.svg','/welcome-banner.webp','/ogp-v2.png','/icon-192-v2.png','/icon-512-v2.png','/icon-maskable-v2.png','/apple-touch-icon-v2.png'].includes(path)&&env.ASSETS)return env.ASSETS.fetch(req);
 const headers={'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','Vary':'Origin'};
 // Same-origin requests only; no cross-origin write access.
 const json=(v,status=200)=>new Response(JSON.stringify(v),{status,headers});
 if(req.method==='OPTIONS'){if(!allowed)return json({error:'origin'},403);return new Response(null,{status:204,headers:{...headers,'Access-Control-Allow-Methods':'GET,POST,PATCH,DELETE,OPTIONS','Access-Control-Allow-Headers':'Content-Type,Authorization','Access-Control-Max-Age':'600'}})}
 if(path==='/health'&&req.method==='GET'){if(!env.BIRTHDAYS)return json({mode:'birthday',registration:false},503);try{await env.BIRTHDAYS.prepare('SELECT 1 FROM birthdays LIMIT 1').first();return json({mode:'birthday',registration:true})}catch{return json({mode:'birthday',registration:false},503)}}
 if(!env.BIRTHDAYS)return json({error:'not_ready'},503);
 try{
  if(req.method==='GET'&&path==='/birthdays/calendar'){
   const {results}=await env.BIRTHDAYS.prepare("SELECT month,day,COUNT(*) AS count,SUM(CASE WHEN source='town' THEN 1 ELSE 0 END) AS town FROM birthdays GROUP BY month,day ORDER BY month,day").all();
   return json({schema:1,days:results,total:results.reduce((n,r)=>n+r.count,0)});
  }
  if(req.method==='GET'&&path==='/birthdays'){
   const m=Number(url.searchParams.get('month')),d=Number(url.searchParams.get('day')),page=Number(url.searchParams.get('page')||0);
   if(!valid(m,d)||!Number.isInteger(page)||page<0||page>2000)return json({error:'invalid_date'},400);
   const q=(url.searchParams.get('q')||'').trim().slice(0,80);
   const where="month=? AND day=? AND (instr(lower(id),lower(?))>0 OR instr(lower(name),lower(?))>0)";
   const count=await env.BIRTHDAYS.prepare('SELECT count(*) AS n FROM birthdays WHERE '+where).bind(m,d,q,q).first();
   const {results}=await env.BIRTHDAYS.prepare('SELECT '+publicFields+' FROM birthdays WHERE '+where+" ORDER BY CASE WHEN source='town' THEN 0 ELSE 1 END, id LIMIT 50 OFFSET ?").bind(m,d,q,q,page*50).all();
   return json({schema:1,records:results,total:count.n,page});
  }
  if(!allowed)return json({error:'origin'},403);
  if(req.method==='POST'&&path==='/birthdays'){
   let v;try{v=await input(req)}catch{return json({error:'invalid_json'},400)}
   const target=parseArticle(v.article_url);
   if(v.consent!==true)return json({error:'invalid_input'},400);
   if(!target)return json({error:articleInputError(v.article_url)},400);
   const id=target.id;
   const existing=await env.BIRTHDAYS.prepare('SELECT id,name,month,day,article_url,article_key,source,manage_hash FROM birthdays WHERE id=?').bind(id).first();
   if(await env.BIRTHDAYS.prepare('SELECT id FROM birthdays WHERE article_key=? AND id<>?').bind(target.key,id).first())return json({error:'article_conflict'},409);
   const conflict=()=>json({error:'confirm_replace',current:existing?{id:existing.id,name:existing.name,month:existing.month,day:existing.day,article_url:existing.article_url}:null},409);
   if(existing&&(v.replace!==true||v.previous_article_url!==existing.article_url))return conflict();
   if(!existing&&v.replace===true)return conflict();
   let entry;try{entry=await resolveArticle(target,env.BIRTHDAYS)}catch(e){return lookupError(e,json)}
   const {month:m,day:d,name}=entry;if(!valid(m,d))return json({error:'date_unavailable'},422);
   const secret=code(),hash=await digest(secret);
   try{const r=existing
     ?await env.BIRTHDAYS.prepare("UPDATE birthdays SET name=?,month=?,day=?,source='self',article_url=?,article_key=?,manage_hash=? WHERE id=? AND article_url=? AND manage_hash IS ?").bind(name,m,d,target.url,target.key,hash,id,existing.article_url,existing.manage_hash).run()
     :await env.BIRTHDAYS.prepare("INSERT INTO birthdays(id,name,month,day,source,article_url,article_key,manage_hash) VALUES(?,?,?,?,'self',?,?,?) ON CONFLICT DO NOTHING").bind(id,name,m,d,target.url,target.key,hash).run();
    if(!r.meta.changes)return json({error:'registration_changed'},409);
   }catch(e){if(String(e).includes('daily registration limit'))return json({error:'daily_limit'},429);throw e}
   return json({id,month:m,day:d,article_url:target.url,manage_code:secret,replaced:!!existing},existing?200:201);
  }
  const match=path.match(/^\/birthdays\/([A-Za-z0-9_]{1,64})$/);
  if(match&&['PATCH','DELETE'].includes(req.method)){
   const id=idOf(match[1]),auth=req.headers.get('Authorization')||'';
   if(!/^Bearer [a-f0-9]{64}$/.test(auth))return json({error:'invalid_code'},403);
   const hash=await digest(auth.slice(7));
   let stmt;
   if(req.method==='PATCH'){let v;try{v=await input(req)}catch{return json({error:'invalid_json'},400)}
    const target=parseArticle(v.article_url);if(!target||target.id!==id)return json({error:'invalid_input'},400);
    if(!await env.BIRTHDAYS.prepare("SELECT id FROM birthdays WHERE id=? AND source='self' AND manage_hash=?").bind(id,hash).first())return json({error:'invalid_code_or_town'},403);
    if(await env.BIRTHDAYS.prepare('SELECT id FROM birthdays WHERE article_key=? AND id<>?').bind(target.key,id).first())return json({error:'already_registered'},409);
    let entry;try{entry=await resolveArticle(target,env.BIRTHDAYS)}catch(e){return lookupError(e,json)}
    if(!valid(entry.month,entry.day))return json({error:'date_unavailable'},422);
    stmt=env.BIRTHDAYS.prepare("UPDATE birthdays SET month=?,day=?,name=?,article_url=?,article_key=? WHERE id=? AND source='self' AND manage_hash=?").bind(entry.month,entry.day,entry.name,target.url,target.key,id,hash);
    const r=await stmt.run();if(!r.meta.changes)return json({error:'invalid_code_or_town'},403);return json({ok:true,month:entry.month,day:entry.day});
   }else stmt=env.BIRTHDAYS.prepare("DELETE FROM birthdays WHERE id=? AND source='self' AND manage_hash=?").bind(id,hash);
   const r=await stmt.run();if(!r.meta.changes)return json({error:'invalid_code_or_town'},403);return json({ok:true});
  }
  return json({error:'not_found'},404);
 }catch{return json({error:'unavailable'},503)}
}};}
export default createWorker();
export {valid,profile};
