"""Discover newcomers forward from 2026-12-05; no historical search API."""
import datetime as dt, json, re, urllib.parse as p, xml.etree.ElementTree as ET
from collections import Counter
from daily import ROOT,JST,Halt,fetch,get,rules_for,ARTICLE,parse_date
from sync import metadata
PATH=ROOT/'site/data/catalog.json'
STATE=ROOT/'engine/debut_state.json'
START='2026-12-05'
TAGS=('はじめてのnote','自己紹介')
FIRST=re.compile(r'はじめての\s*note|初めての\s*note|初投稿|noteデビュー|note初投稿',re.I)
RESTART=re.compile(r'再開|復帰|出戻り|再投稿|再スタート|再出発|リスタート|(?:[2-9２-９]|[1-9][0-9])\s*(?:回目|本目|記事目)|(?:二|三|四|五)回目')
HOSTS={'assets.st-note.com','images.st-note.com','note-cdn.com'}
def image_url(s):
    if not isinstance(s,str):return None
    u=p.urlsplit(s)
    return s if u.scheme=='https' and u.hostname in HOSTS and not u.username and not u.password and len(s)<2500 else None
def intro(title,tags):
    return bool(not RESTART.search(title) and (FIRST.search(title) or 'はじめてのnote' in tags or ('自己紹介' in tags and '自己紹介' in title)))
def rss_items(raw):
    root=ET.fromstring(raw)
    if root.tag!='rss':raise ValueError('invalid RSS')
    rows=[]
    for item in root.findall('./channel/item'):
        url=(item.findtext('link') or '').split('?')[0].rstrip('/')
        match=ARTICLE.fullmatch(url)
        if not match:continue
        try:day,clock=parse_date(item.findtext('pubDate') or '')
        except (ValueError,TypeError,AttributeError):continue
        rows.append(dict(id=match[1],url=url,date=day,time=clock,title=item.findtext('title') or '',name=item.findtext('{http://purl.org/dc/elements/1.1/}creator') or match[1]))
    return rows
def first_rss(rows,x):
    if not rows or any(r['id']!=x['id'] for r in rows):return 'unavailable'
    if any((r['date'],r['time'])<(x['date'],x['time']) for r in rows):return 'older_post'
    if len(rows)!=1:return 'multiple_posts'
    return 'single_match' if rows[0]['url']==x['url'] and rows[0]['date']==x['date'] else 'unavailable'
def article(page,x,today):
    m=metadata(page).meta
    published=m.get('article:published_time') or m.get('datePublished')
    if not published:
        vals=set(re.findall(r'"datePublished"\s*:\s*"([^"]+)"',page))
        if len(vals)==1:published=vals.pop()
    if not published:return None
    try:day,clock=parse_date(published)
    except (ValueError,TypeError):return None
    title=m.get('og:title','')
    title=title.rsplit('｜',1)[0] if '｜' in title else title
    tags=x.get('tags',[])
    if not title or not intro(title,tags) or day!=x['date'] or not START<=day<=today:return None
    strong=bool(FIRST.search(title) or 'はじめてのnote' in tags)
    return dict(id=x['id'],name=x['name'],date=day,time=clock,title=title,url=x['url'],thumbnail=image_url(m.get('og:image')),status='rss_single',royal=False,source='tag_and_creator_rss',tags=tags,evidence=('初投稿の表現・タグ' if strong else '自己紹介タグ・タイトル')+'と公開日時・本人RSSの唯一の記事が一致。削除・非公開記事やRSSの収録制限は確認不可。',added=today,checked=today)
def reader_items(payload,today):
    """Accept only already obtained public article metadata from Nero Swipe Reader.
    No cookies, owner identity, body, likes, descriptions or account data."""
    if not isinstance(payload,dict) or payload.get('format')!='royal-origin-hashtag-v1':
        return []
    tag=payload.get('hashtag')
    if tag not in TAGS:return []
    items=payload.get('items')
    if not isinstance(items,list) or len(items)>200:return []
    result=[]
    for row in items:
        if not isinstance(row,dict):continue
        url=row.get('url','')
        if not isinstance(url,str):continue
        m=ARTICLE.fullmatch(url)
        if not m:continue
        id=m[1]
        if row.get('urlname')!=id:continue
        try:day,clock=parse_date(row.get('publishAt') or '')
        except (ValueError,TypeError,AttributeError):continue
        title=row.get('name','');name=row.get('nickname','')
        if not isinstance(title,str) or not isinstance(name,str) or not START<=day<=today or not intro(title,[tag]):continue
        result.append(dict(id=id,url=url,date=day,time=clock,title=title[:300],name=name[:120] or id,tags=[tag]))
    return result

def slot_key(now):
    return now.date().isoformat()+'-'+str(now.hour//6)

def save(path,obj):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
def main():
    now=dt.datetime.now(JST);today=now.date().isoformat()
    data=json.loads(PATH.read_text());cfg=json.loads((ROOT/'engine/config.json').read_text())
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    slot=slot_key(now)
    last_slot=state.get('last_slot')
    if last_slot==slot:print('Debut discovery already ran this six-hour slot; no requests.');return
    if state.get('last_day')==today and state.get('halted'):print('Debut access halted for today; no requests.');return
    spent=state.get('daily_attempts',0) if state.get('last_day')==today else 0
    # Existing v1 run may already have used the daily budget.
    if state.get('last_day')==today and 'daily_attempts' not in state:spent=int(data.get('debut_stats',{}).get('attempts',0))
    budget=max(0,min(3,12-spent))
    exclude=set(cfg.get('allowed_ids',[]))|set(cfg.get('exclude',[]))
    rows={r['id']:r for r in data.get('debuts',[]) if r['id'] not in exclude and r['date']>=START}
    queue={x['url']:x for x in state.get('queue',[]) if x['id'] not in exclude and x['id'] not in rows and START<=x['date']<=today and ARTICLE.fullmatch(x['url'])}
    done=set(state.get('done',[]));tries=state.get('tries',{})
    before=len(rows);stats=Counter();errors=[];stopped=False;oldest=str(now.date()-dt.timedelta(days=7));feed_ranges={}
    # Manually provided public metadata exports are just leads, not trusted first-post proof.
    for file in sorted((ROOT/'engine/debut_imports').glob('*.json'))[:10]:
        try:
            if file.stat().st_size>500_000:continue
            for x in reader_items(json.loads(file.read_text()),today):
                if x['id'] not in exclude and x['id'] not in rows and x['url'] not in done:
                    item=queue.setdefault(x['url'],{**x,'tags':[]})
                    item['tags']=sorted(set(item.get('tags',[]))|set(x['tags']))
        except (ValueError,OSError):errors.append('import invalid')
    # Keep the backlog bounded. Previously accepted records remain permanently.
    expired=[url for url,x in queue.items() if x['date']<max(START,oldest)]
    for url in expired:queue.pop(url,None)
    stats['expired']=len(expired)
    print('DEBUT start',START,'today',today,flush=True)
    try:
        rules=rules_for(fetch('https://note.com/robots.txt',200_000).decode().splitlines())
        if not rules:raise Halt('robots rules unavailable')
        for tag in TAGS:
            try:
                items=rss_items(get('https://note.com/hashtag/'+p.quote(tag,safe='')+'/rss',rules))
                stats['rss_ok']+=1;stats['feed_items']+=len(items)
                feed_ranges[tag]={'count':len(items),'oldest':min((r['date'] for r in items),default=None),'newest':max((r['date'] for r in items),default=None)}
                for x in items:
                    if x['id'] not in exclude and x['id'] not in rows and max(START,oldest)<=x['date']<=today and intro(x['title'],[tag]) and x['url'] not in done:
                        item=queue.setdefault(x['url'],{**x,'tags':[]})
                        item['tags']=sorted(set(item.get('tags',[]))|{tag})
            except Halt:raise
            except Exception as e:errors.append('tag '+type(e).__name__)
        # Fresh items first: the single-entry signal may disappear as authors post again.
        order=sorted(queue.values(),key=lambda x:(x['date'],x['time'],x['url']),reverse=True)
        print('DEBUT feeds',json.dumps(feed_ranges,ensure_ascii=False),'queued',len(queue),flush=True)
        # Alternate newest and oldest leads so a busy tag cannot starve yesterday's queue.
        if now.hour//6%2:order.reverse()
        for x in order[:budget]:
            url=x['url'];id=x['id']
            if id in rows:done.add(url);queue.pop(url,None);continue
            stats['attempts']+=1
            try:
                author=rss_items(get('https://note.com/'+id+'/rss',rules))
                verdict=first_rss(author,x);stats[verdict]+=1
                if verdict=='single_match':
                    stats['article_attempts']+=1
                    r=article(get(url,rules).decode('utf-8','replace'),x,today)
                    if r:
                        rows[id]=r;stats['accepted']+=1
                        if r['thumbnail']:stats['thumbnails']+=1
                    else:stats['article_mismatch']+=1
                if verdict=='unavailable' and tries.get(url,0)<1:tries[url]=tries.get(url,0)+1
                else:done.add(url);queue.pop(url,None)
            except Halt:raise
            except Exception as e:
                tries[url]=tries.get(url,0)+1
                if tries[url]>=2:done.add(url);queue.pop(url,None)
                errors.append('candidate '+type(e).__name__)
            print('DEBUT checked',stats['attempts'],'accepted',stats['accepted'],flush=True)
    except Exception as e:
        stopped=True;errors.append(str(e)[:120])
    data['debut_schema']=1
    data['debuts']=sorted(rows.values(),key=lambda r:(r['date'],r['time'],r['id']),reverse=True)
    data['debut_stats']=dict(start=START,window_start=max(START,oldest),updated=now.isoformat(timespec='minutes'),total=len(rows),added=len(rows)-before,queued=len(queue),daily_attempts=spent+stats['attempts'],daily_limit=12,stopped=stopped,errors=errors[:8],feed_ranges=feed_ranges,**dict(stats))
    state.update(last_day=today,last_slot=slot,daily_attempts=spent+stats['attempts'],halted=stopped,queue=list(queue.values()),done=sorted(done),tries=tries)
    save(PATH,data);save(STATE,state)
    print('DEBUT RESULTS',json.dumps(data['debut_stats'],ensure_ascii=False),flush=True)
if __name__=='__main__':main()
