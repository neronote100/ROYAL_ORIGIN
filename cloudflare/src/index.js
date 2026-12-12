// Free Worker: edge-cache public catalog; no note requests or paid API calls.
export default {
 async fetch(request,env,ctx) {
  const u=new URL(request.url);
  const headers={'Access-Control-Allow-Origin':env.ALLOWED_ORIGIN,'Vary':'Origin','Content-Type':'application/json; charset=utf-8','Cache-Control':'public, max-age=300','X-Content-Type-Options':'nosniff'};
  const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers});
  if(request.method!=='GET')return json({error:'read only'},405);
  if(u.pathname==='/health')return json({status:'ok',mode:'read-only edge cache',note_requests:0});
  if(!['/catalog','/search'].includes(u.pathname))return json({error:'not found'},404);
  try{
   const key=new Request(u.origin+'/catalog-cache-v1');
   let cached=await caches.default.match(key);
   if(!cached){
    let upstream=await fetch(env.CATALOG_URL,{cf:{cacheTtl:300,cacheEverything:true}});
    if(!upstream.ok)return json({error:'catalog unavailable'},503);
    const raw=await upstream.text();
    cached=new Response(raw,{headers:{'Content-Type':'application/json','Cache-Control':'public, max-age=300'}});
    ctx.waitUntil(caches.default.put(key,cached.clone()));
   }
   if(u.pathname==='/catalog')return new Response(cached.body,{headers});
   const data=await cached.json(),from=u.searchParams.get('from')||'',to=u.searchParams.get('to')||'',royal=u.searchParams.get('royal')==='1';
   if((from&&!/^\d{4}-\d{2}-\d{2}$/.test(from))||(to&&!/^\d{4}-\d{2}-\d{2}$/.test(to))||(from&&to&&from>to))return json({error:'invalid range'},400);
   const rows=(data.records||[]).filter(r=>(!from||r.date>=from)&&(!to||r.date<=to)&&(!royal||r.royal));
   return json({updated:data.updated,total:rows.length,records:rows.slice(0,500),truncated:rows.length>500});
  }catch{return json({error:'catalog unavailable'},503)}
 }
};
