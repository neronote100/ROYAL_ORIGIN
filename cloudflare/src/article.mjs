// User-submitted article only. No crawling, internal API, credentials or redirects.
const UA='RoyalOrigin/2.0 (+https://github.com/neronote100/ROYAL_ORIGIN)';
export function parseArticle(s){
 if(typeof s!=='string'||s.length>400)return null;
 try{const u=new URL(s.trim());if(u.protocol!=='https:'||u.hostname!=='note.com'||u.port||u.username||u.password)return null;
 const m=u.pathname.match(/^\/([A-Za-z0-9_]{1,64})\/n\/(n[a-f0-9]{6,64})\/?$/);if(!m)return null;
 return {id:m[1].toLowerCase(),key:m[2],url:'https://note.com/'+m[1].toLowerCase()+'/n/'+m[2]};}catch{return null}
}
export function articleInputError(s){
 if(parseArticle(s))return null;
 try{const u=new URL(typeof s==='string'?s.trim():'');if(u.protocol==='https:'&&u.hostname==='note.com'&&!u.port&&!u.username&&!u.password&&/^\/[A-Za-z0-9_]{1,64}\/?$/.test(u.pathname))return 'creator_url';}catch{}
 return 'invalid_article_url';
}
const entities=s=>s.replace(/&(?:amp|quot|apos|lt|gt|#\d+|#x[0-9a-f]+);/gi,x=>{const k=x.slice(1,-1).toLowerCase();if(k[0]==='#'){const n=k[1]==='x'?parseInt(k.slice(2),16):Number(k.slice(1));return n>=0&&n<=0x10ffff?String.fromCodePoint(n):''}return {amp:'&',quot:'"',apos:"'",lt:'<',gt:'>'}[k]||x});
function attrs(s){const a={};for(const m of s.matchAll(/([^\s=\/<>]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/g))a[m[1].toLowerCase()]=entities(m[2]??m[3]??m[4]);return a}
export function extractArticle(html,target,now=Date.now()){
 const end=html.search(/<\/head\s*>/i);if(end<0)return null;
 const head=html.slice(0,end),meta=new Map(),canonical=[];
 for(const m of head.matchAll(/<meta\b(?:[^>"']|"[^"]*"|'[^']*')*>/gi)){const a=attrs(m[0]),k=a.property||a.name||a.itemprop;if(k&&a.content){if(!meta.has(k))meta.set(k,new Set());meta.get(k).add(a.content)}}
 for(const m of head.matchAll(/<link\b(?:[^>"']|"[^"]*"|'[^']*')*>/gi)){const a=attrs(m[0]);if(a.rel?.toLowerCase()==='canonical'&&a.href)canonical.push(a.href)}
 const one=k=>meta.get(k)?.size===1?[...meta.get(k)][0]:null;
 const urls=[...canonical,...(one('og:url')?[one('og:url')]:[])];if(!urls.length||urls.some(u=>parseArticle(u)?.url!==target.url))return null;
 if(meta.get('og:url')?.size>1||meta.get('article:published_time')?.size>1||meta.get('datePublished')?.size>1)return null;
 // note's actual article HTML contains datePublished in structured data, not a meta tag.
 // Require the canonical article identity above and one unambiguous structured date.
 const structured=[...new Set([...html.matchAll(/"datePublished"\s*:\s*"([^"]+)"/g)].map(m=>m[1]))];
 if(structured.length>1)return null;
 const stamps=[one('article:published_time'),one('datePublished'),...structured].filter(Boolean);if(!stamps.length)return null;
 const times=stamps.map(s=>/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2})$/.test(s)?Date.parse(s):NaN);
 if(times.some(t=>!Number.isFinite(t)||t>now||t!==times[0]))return null;
 const jst=new Date(times[0]+9*3600000),title=one('og:title');
 if(!title)return null;
 const name=title.includes('｜')?title.slice(title.lastIndexOf('｜')+1).trim().slice(0,120):target.id;
 return {id:target.id,key:target.key,url:target.url,month:jst.getUTCMonth()+1,day:jst.getUTCDate(),name:name||target.id};
}
export function robotsAllows(text,url){
 const groups=[];let agents=[],rules=[],started=false;
 for(const line of text.split(/\r?\n/)){const m=line.split('#')[0].match(/^\s*([^:]+):\s*(.*?)\s*$/);if(!m)continue;const k=m[1].trim().toLowerCase(),v=m[2];if(k==='user-agent'){if(started){groups.push({agents,rules});agents=[];rules=[];started=false}agents.push(v.toLowerCase())}else if(['allow','disallow'].includes(k)&&agents.length){started=true;if(v)rules.push([k,v])}}
 if(agents.length)groups.push({agents,rules});
 const matches=groups.flatMap(g=>g.agents.filter(a=>a!=='*'&&a&&UA.toLowerCase().startsWith(a)).map(a=>({len:a.length,rules:g.rules})));
 const relevant=matches.length?matches.filter(x=>x.len===Math.max(...matches.map(y=>y.len))).flatMap(x=>x.rules):groups.filter(g=>g.agents.includes('*')).flatMap(g=>g.rules);
 if(!groups.some(g=>g.agents.includes('*'))&&!matches.length)return false;
 const u=new URL(url),path=u.pathname+u.search;let best=-1,allowed=true;
 for(const [kind,pattern] of relevant){const end=pattern.endsWith('$'),s=end?pattern.slice(0,-1):pattern;const re=new RegExp('^'+s.split('*').map(x=>x.replace(/[.*+?^$\x24{}()|[\]\\]/g,'\\$&')).join('.*')+(end?'$':''));
 if(re.test(path)){const len=s.replaceAll('*','').length;if(len>best||(len===best&&kind==='allow')){best=len;allowed=kind==='allow'}}}
 return allowed;
}
async function limitedText(r,limit){if(!r.body)throw Error('article_unavailable');const reader=r.body.getReader(),decoder=new TextDecoder();let n=0,out='';try{while(true){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>limit)throw Error('article_unavailable');out+=decoder.decode(value,{stream:true})}return out+decoder.decode()}finally{await reader.cancel().catch(()=>{})}}
let robotsCache=null,robotsAt=0;
export async function lookup(target,db,fetcher=fetch){
 const now=Date.now(),stop=await db.prepare('SELECT until_ms FROM lookup_stop WHERE id=1').first();
 if(stop&&stop.until_ms>now)throw Error('note_paused');
 // Atomically reserve a limited attempt before any note request, including failures.
 const day=new Date(now+9*3600000).toISOString().slice(0,10);
 const budget=await db.prepare('INSERT INTO lookup_budget(day,used) VALUES(?,1) ON CONFLICT(day) DO UPDATE SET used=used+1 WHERE used<100 RETURNING used').bind(day).first();
 if(!budget)throw Error('lookup_limit');
 async function get(url){const r=await fetcher(url,{redirect:'manual',headers:{'User-Agent':UA,Accept:'text/html,text/plain'},signal:AbortSignal.timeout(10000)});
 if([401,403,429,503].includes(r.status)||(url.endsWith('/robots.txt')&&r.status>=300&&r.status<400)){
  const nextJst=Math.floor((now+9*3600000)/86400000+1)*86400000-9*3600000;
  const retry=r.headers.get('Retry-After'),until=retry&&/^\d+$/.test(retry)?now+Number(retry)*1000:Date.parse(retry||'');
  await db.prepare('INSERT INTO lookup_stop(id,until_ms) VALUES(1,?) ON CONFLICT(id) DO UPDATE SET until_ms=max(until_ms,excluded.until_ms)').bind(Math.max(nextJst,Number.isFinite(until)?until:0)).run();throw Error('note_paused');
 }
 if(url===target.url&&[404,410].includes(r.status))throw Error('article_not_found');
 if(url===target.url&&r.status>=300&&r.status<400)throw Error('article_redirect');
 if(!r.ok)throw Error('article_unavailable');return r}
 if(!robotsCache||now-robotsAt>3600000){const r=await get('https://note.com/robots.txt');robotsCache=await limitedText(r,200000);robotsAt=now}
 if(!robotsAllows(robotsCache,target.url))throw Error('note_paused');
 const r=await get(target.url);if(r.status!==200||!/^text\/html(?:;|$)/i.test(r.headers.get('Content-Type')||''))throw Error('article_unavailable');
 const html=await limitedText(r,3000000),result=extractArticle(html,target,now);
 if(!result)throw Error('date_unavailable');return result;
}
