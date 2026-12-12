// Free Worker: edge-cache public catalog; no note requests or paid API calls.
export default {
 async fetch(request,env,ctx) {
  const u=new URL(request.url);
  const headers={'Access-Control-Allow-Origin':env.ALLOWED_ORIGIN,'Vary':'Origin','Content-Type':'application/json; charset=utf-8','Cache-Control':'public, max-age=300','X-Content-Type-Options':'nosniff'};
  const json=(data,status=200)=>new Response(JSON.stringify(data),{status,headers});
  if(request.method!=='GET')return json({error:'read only'},405);
  if(u.pathname==='/health')return json({status:'ok',mode:'read-only edge cache',note_requests:0});
  if(!['/catalog','/search','/sync','/debuts'].includes(u.pathname))return json({error:'not found'},404);
  try{
   const key=new Request(u.origin+'/catalog-cache-debut-v1');
   let cached=await caches.default.match(key);
   if(!cached){
    let upstream=await fetch(env.CATALOG_URL,{cf:{cacheTtl:300,cacheEverything:true}});
    if(!upstream.ok)return json({error:'catalog unavailable'},503);
    const data=await upstream.json();if(data.scope!=='members_20261212_v2')return json({error:'catalog update pending'},503);const allow=new Set(["nero_notelover","wise_rat6355","sui_ai_drawing","hip_badger4262","kan_mina867","hono9556","fresh_loris1944","zoohones","ai_08creator","akari_seaart","kanu2434","aiby_masuhiyo","lofty_eagle5366","tenkai_notes","holy_zebra4796","lithe_murre6431","galatea_note","nisetarzan","gifted_owl2148","sharotto","digital_sashimi","juicy_flea5682","lazyreiji1228","yume_suisho","ojisan_chinpan","vivid_honest7436","late_mugi6","miyavin03","soh_style_work","prettyracoon_c","mute_mink3681","good_ixia6698","fcs_homecenter","fukurai_mone","00irea00","mulcombox","fashion_life01","noble_yarrow4431","airoumu_rin","saigo_wa_kan","nori_mochi2026","yokayoka5103","kuromame_tsumugi","okashina_cycle"]);data.records=(data.records||[]).filter(r=>allow.has(r.id));data.royal_members=(data.royal_members||[]).filter(r=>allow.has(r.id));const days=new Set(data.records.map(r=>r.date));data.sync_candidates=(data.sync_candidates||[]).filter(r=>!allow.has(r.id)&&days.has(r.date)&&r.royal===false);const raw=JSON.stringify(data);
    cached=new Response(raw,{headers:{'Content-Type':'application/json','Cache-Control':'public, max-age=300'}});
    ctx.waitUntil(caches.default.put(key,cached.clone()));
   }
   if(u.pathname==='/catalog')return new Response(cached.body,{headers});
   const data=await cached.json(),from=u.searchParams.get('from')||'',to=u.searchParams.get('to')||'',royal=u.searchParams.get('royal')==='1';
   if((from&&!/^\d{4}-\d{2}-\d{2}$/.test(from))||(to&&!/^\d{4}-\d{2}-\d{2}$/.test(to))||(from&&to&&from>to))return json({error:'invalid range'},400);
   if(u.pathname==='/debuts'){const rows=(data.debuts||[]).filter(r=>(!from||r.date>=from)&&(!to||r.date<=to)).sort((a,b)=>(b.date+' '+b.time).localeCompare(a.date+' '+a.time));return json({updated:data.debut_stats?.updated,total:rows.length,records:rows.slice(0,500),truncated:rows.length>500});}if(u.pathname==='/sync'){const member=data.records.find(r=>r.id===u.searchParams.get('member'));if(!member)return json({error:'unknown member'},404);const peers=(data.sync_candidates||[]).filter(r=>r.date===member.date).sort((a,b)=>(Number.isInteger(b.followers)?b.followers:-1)-(Number.isInteger(a.followers)?a.followers:-1));return json({member:member.id,date:member.date,records:peers});}const rows=(data.records||[]).filter(r=>(!from||r.date>=from)&&(!to||r.date<=to)&&(!royal||r.royal));
   return json({updated:data.updated,total:rows.length,records:rows.slice(0,500),truncated:rows.length>500});
  }catch{return json({error:'catalog unavailable'},503)}
 }
};
