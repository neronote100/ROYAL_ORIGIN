"""Import user-supplied public hashtag search exports without contacting note."""
import datetime as dt, hashlib, json, os
from debut import ROOT, PATH, STATE, START, JST, reader_items, save, known_older
def merge_exports(state,data,files,today,exclude):
    queue={x['url']:x for x in state.get('queue',[])}
    done=set(state.get('done',[]))
    accepted={r['id'] for r in data.get('debuts',[])}
    seen=state.get('observed',{})
    processed=set(state.get('reader_import_hashes',[]))
    stats=dict(files=0,rows=0,new=0,duplicate=0,excluded=0,invalid=0)
    for raw in files:
        if len(raw)>500000:stats['invalid']+=1;continue
        digest=hashlib.sha256(raw).hexdigest()
        if digest in processed:continue
        try:payload=json.loads(raw);rows=reader_items(payload,today)
        except (ValueError,TypeError,OverflowError):stats['invalid']+=1;continue
        if not rows:stats['invalid']+=1;continue
        processed.add(digest);stats['files']+=1
        for x in rows:
            stats['rows']+=1
            url=x['url']
            if x['id'] in exclude or x['id'] in accepted or url in done or known_older(seen,x):
                stats['excluded']+=1;continue
            if url in queue:
                stats['duplicate']+=1
                item=queue[url];item['reader_reported']=True
                if not item.get('thumbnail'):item['thumbnail']=x.get('thumbnail')
                if not item.get('published_at'):item['published_at']=x['published_at']
            else:
                queue[url]=x;stats['new']+=1
    state['queue']=list(queue.values());state['reader_import_hashes']=sorted(processed)
    if stats['files']:
        state['reader_last_import']=dt.datetime.now(JST).isoformat(timespec='minutes')
        data.setdefault('debut_stats',{}).update(queued=len(queue),reader_import=stats,reader_last_import=state['reader_last_import'])
    return stats
def main():
    today=dt.datetime.now(JST).date().isoformat()
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    data=json.loads(PATH.read_text());cfg=json.loads((ROOT/'engine/config.json').read_text())
    exclude=set(cfg.get('allowed_ids',[]))|set(cfg.get('exclude',[]))
    files=sorted((ROOT/'engine/debut_imports').glob('*.json'),key=lambda p:p.name,reverse=True)[:100]
    supplied=os.environ.get('ORIGIN_READER_JSON','').strip()
    if supplied:
        raw=supplied.encode('utf-8')
        # Manual inputs are limited to one exact-tag snapshot, never executed as code.
        if len(raw)>200000:raise SystemExit('Reader JSON exceeds 200 KB')
        try:payload=json.loads(raw)
        except ValueError:raise SystemExit('Invalid reader JSON')
        if not reader_items(payload,today):raise SystemExit('No valid exact-tag articles in reader JSON')
        sources=[raw]
    else:sources=[]
    sources.extend(p.read_bytes() for p in files if p.stat().st_size<=500000)
    stats=merge_exports(state,data,sources,today,exclude)
    if stats['files']:
        save(STATE,state);save(PATH,data)
    print('READER IMPORT',json.dumps(stats,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
