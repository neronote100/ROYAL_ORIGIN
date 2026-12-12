"""Discover newcomers forward from 2026-12-05; no historical search API."""
import datetime as dt, json, re, email.utils, urllib.parse as p, xml.etree.ElementTree as ET
from collections import Counter
from daily import ROOT,JST,Halt,fetch,get,rules_for,ARTICLE,parse_date
from sync import metadata
PATH=ROOT/'site/data/catalog.json'
STATE=ROOT/'engine/debut_state.json'
START='2026-12-05'
TAGS=('はじめてのnote',)
STRONG_TAGS=set(TAGS)
RSS_MAX=25
DAILY_LIMIT=24
V2_START='2026-12-12'
FIRST=re.compile(r'はじめての\s*note|初めての\s*note|初投稿|noteデビュー|note初投稿',re.I)
RESTART=re.compile(r'再開|復帰|出戻り|再投稿|再スタート|再出発|リスタート|(?:[2-9２-９]|[1-9][0-9])\s*(?:回目|本目|記事目)|(?:二|三|四|五)回目')
HOSTS={'assets.st-note.com','images.st-note.com','note-cdn.com'}
def image_url(s):
    if not isinstance(s,str):return None
    u=p.urlsplit(s)
    return s if u.scheme=='https' and u.hostname in HOSTS and not u.username and not u.password and len(s)<2500 else None
def intro(title,tags):
    return bool('はじめてのnote' in tags and not RESTART.search(title))
def timestamp(value):
    try:d=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    except ValueError:d=email.utils.parsedate_to_datetime(value)
    if d.tzinfo is None:d=d.replace(tzinfo=JST)
    return d.astimezone(JST).isoformat(timespec='seconds')
def rss_items(raw):
    root=ET.fromstring(raw)
    if root.tag!='rss':raise ValueError('invalid RSS')
    items=root.findall('./channel/item')
    rows=[]
    for item in items:
        url=(item.findtext('link') or '').split('?')[0].rstrip('/')
        match=ARTICLE.fullmatch(url)
        if not match:continue
        try:
            stamp=timestamp(item.findtext('pubDate') or '')
            day,clock=parse_date(stamp)
        except (ValueError,TypeError,AttributeError,OverflowError):continue
        thumb=item.find('{http://search.yahoo.com/mrss/}thumbnail')
        thumb_url=(thumb.text or thumb.get('url')) if thumb is not None else None
        rows.append(dict(id=match[1],url=url,date=day,time=clock,published_at=stamp,title=(item.findtext('title') or '')[:500],name=(item.findtext('{https://note.com}creatorName') or item.findtext('{http://purl.org/dc/elements/1.1/}creator') or match[1])[:150],thumbnail=image_url(thumb_url.strip() if isinstance(thumb_url,str) else None),feed_count=len(items)))
    return rows
def stamp(r):
    return r.get('published_at') or r['date']+'T'+r['time']+':00+09:00'
def first_rss(rows,x):
    if not rows or any(r['id']!=x['id'] for r in rows):return 'unavailable'
    match=[r for r in rows if r['url']==x['url'] and r['date']==x['date']]
    if len(match)!=1:return 'unavailable'
    actual=match[0]
    if x.get('published_at') and stamp(x)!=stamp(actual):return 'unavailable'
    if any(stamp(r)<stamp(actual) for r in rows):return 'older_post'
    if any(r['url']!=actual['url'] and stamp(r)==stamp(actual) for r in rows):return 'ambiguous_time'
    count=max(r.get('feed_count',len(rows)) for r in rows)
    if count!=len(rows) or len({r['url'] for r in rows})!=len(rows):return 'incomplete_feed'
    if count>=RSS_MAX:return 'full_feed'
    return 'single_match' if len(rows)==1 else 'oldest_match'
def rss_record(rows,x,today):
    verdict=first_rss(rows,x)
    if verdict not in ('single_match','oldest_match'):return verdict,None
    r=next(r for r in rows if r['url']==x['url'])
    tags=x.get('tags',[])
    if not START<=r['date']<=today or not intro(r['title'],tags):return 'title_mismatch',None
    if not x.get('trusted_tag') and not x.get('reader_reported') and not FIRST.search(r['title']):return 'tag_unverified',None
    return verdict,dict(id=r['id'],name=r['name'],date=r['date'],time=r['time'],published_at=stamp(r),title=r['title'],url=r['url'],thumbnail=r.get('thumbnail') or x.get('thumbnail'),status='rss_single' if verdict=='single_match' else 'rss_oldest',royal=False,source='reader_export_and_creator_rss' if x.get('reader_reported') and not x.get('trusted_tag') else 'tag_and_creator_rss',tags=tags,evidence=('リーダーのタグ検索結果（提供データ）と' if x.get('reader_reported') and not x.get('trusted_tag') else '')+'本人の公開RSS '+str(len(rows))+'件の最古記事と一致。25件未満でも全履歴や削除・非公開記事は確認不可。',added=today,checked=today)
def observe(seen,r,today):
    old=seen.get(r['id'])
    if not old or stamp(r)<old['stamp']:
        seen[r['id']]={'stamp':stamp(r),'url':r['url'],'seen':today}
    else:old['seen']=today
def known_older(seen,x):
    old=seen.get(x['id'])
    return bool(old and old['url']!=x['url'] and old['stamp']<stamp(x))
def capture(rows,tag,today,oldest,exclude,accepted,done,queue,seen,stats):
    if tag not in TAGS:return
    for x in rows:
        if x['id'] not in exclude and x['date']<=today:observe(seen,x,today)
    for x in rows:
        if x['id'] in exclude or x['id'] in accepted or x['url'] in done or not oldest<=x['date']<=today or not intro(x['title'],[tag]):continue
        if known_older(seen,x):
            done.add(x['url']);stats['local_older']+=1;continue
        item=queue.setdefault(x['url'],{**x,'tags':[]})
        # Official feed supplies trusted tag evidence and metadata for old queue entries.
        tags=sorted(set(item.get('tags',[]))|{tag})
        item.update(x,tags=tags,trusted_tag=True)
        stats['captured']+=1
def scheduled_tags(hour,bootstrap=False):
    return TAGS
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
        try:
            published=timestamp(row.get('publishAt') or '')
            day,clock=parse_date(published)
        except (ValueError,TypeError,AttributeError):continue
        title=row.get('name','');name=row.get('nickname','')
        if not isinstance(title,str) or not isinstance(name,str) or not START<=day<=today or not intro(title,[tag]):continue
        result.append(dict(id=id,url=url,date=day,time=clock,published_at=published,title=title[:300],name=name[:120] or id,tags=[tag],thumbnail=image_url(row.get('thumbnail')),reader_reported=True))
    return sorted({r['url']:r for r in result}.values(),key=stamp,reverse=True)[:50]

def slot_key(now):
    return now.date().isoformat()+'-'+str(now.hour)+'-'+str(now.minute//30)

def save(path,obj):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
def main():
    now=dt.datetime.now(JST);today=now.date().isoformat();slot=slot_key(now)
    data=json.loads(PATH.read_text());cfg=json.loads((ROOT/'engine/config.json').read_text())
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    v2=state.get('engine_version')==3
    if v2 and state.get('last_slot')==slot:print('Debut already ran this half-hour; no requests.');return
    if state.get('last_day')==today and state.get('halted'):print('Debut access halted for today; no requests.');return
    spent=state.get('daily_attempts',0) if state.get('last_day')==today else 0
    # Honor the old daily cap on migration day. Thereafter one RSS request per
    # verification permits 24 checks, no greater than the former 12x2 requests.
    cap=12 if today<=V2_START else DAILY_LIMIT
    budget=max(0,min(1,cap-spent)) if now.minute>=30 else 0
    exclude=set(cfg.get('allowed_ids',[]))|set(cfg.get('exclude',[]))
    rows={r['id']:r for r in data.get('debuts',[]) if r['id'] not in exclude and r['date']>=START and 'はじめてのnote' in r.get('tags',[])}
    queue={x['url']:x for x in state.get('queue',[]) if x['id'] not in exclude and x['id'] not in rows and START<=x['date']<=today and ARTICLE.fullmatch(x['url']) and 'はじめてのnote' in x.get('tags',[])}
    # The previous queue was directly captured from official tags, unless imported.
    # Do not assume historical unlabelled imports were trusted.
    seen=state.get('observed',{});done=set(state.get('done',[]));tries=state.get('tries',{})
    before=len(rows);stats=Counter();errors=[];stopped=False;oldest=max(START,str(now.date()-dt.timedelta(days=7)));feed_ranges={k:v for k,v in state.get('feed_ranges',{}).items() if k in TAGS}
    for file in sorted((ROOT/'engine/debut_imports').glob('*.json'))[:10]:
        try:
            if file.stat().st_size>500_000:continue
            for x in reader_items(json.loads(file.read_text()),today):
                if x['id'] not in exclude and x['id'] not in rows and x['url'] not in done:
                    item=queue.setdefault(x['url'],{**x,'tags':[]})
                    item['tags']=sorted(set(item.get('tags',[]))|set(x['tags']))
                    item['reader_reported']=True
                    if not item.get('thumbnail'):item['thumbnail']=x.get('thumbnail')
                    if not item.get('published_at'):item['published_at']=x['published_at']
        except (ValueError,OSError):errors.append('import invalid')
    # Allow seven-day discovery plus up to 14 days for the verification backlog.
    expiry=max(START,str(now.date()-dt.timedelta(days=14)))
    expired=[url for url,x in queue.items() if x['date']<expiry]
    for url in expired:queue.pop(url,None)
    stats['expired']=len(expired)
    print('DEBUT capture phase',slot,flush=True)
    try:
        rules=rules_for(fetch('https://note.com/robots.txt',200_000).decode().splitlines())
        if not rules:raise Halt('robots rules unavailable')
        for tag in scheduled_tags(now.hour,not v2):
            try:
                items=rss_items(get('https://note.com/hashtag/'+p.quote(tag,safe='')+'/rss',rules))
                stats['rss_ok']+=1;stats['feed_items']+=len(items)
                feed_ranges[tag]={'count':len(items),'oldest':min((stamp(r) for r in items),default=None),'newest':max((stamp(r) for r in items),default=None),'sampled_at':now.isoformat(timespec='minutes'),'images':sum(bool(r.get('thumbnail')) for r in items)}
                capture(items,tag,today,oldest,exclude,rows,done,queue,seen,stats)
            except Halt:raise
            except Exception as e:errors.append('tag '+type(e).__name__)
        # First persist captured leads. Verification is separate and cannot erase discovery progress.
        for url,x in list(queue.items()):
            if known_older(seen,x):
                done.add(url);queue.pop(url);stats['local_older']+=1
        state.update(engine_version=3,last_day=today,last_slot=slot,daily_attempts=spent,halted=False,queue=list(queue.values()),done=sorted(done),tries=tries,observed=seen,feed_ranges=feed_ranges)
        save(STATE,state)
        print('DEBUT capture saved',len(queue),'local excluded',stats['local_older'],flush=True)
        # Prefer explicit first-post markers, alternate age to avoid starving old leads.
        order=sorted(queue.values(),key=lambda x:(stamp(x),x['url']),reverse=not bool(now.hour%2))
        order.sort(key=lambda x:(not x.get('reader_reported'),not bool(FIRST.search(x['title']))))
        print('DEBUT verify phase budget',budget,flush=True)
        for x in order[:budget]:
            url=x['url'];id=x['id']
            if id in rows:done.add(url);queue.pop(url,None);continue
            stats['attempts']+=1
            # Reserve attempt before network request so a crash cannot reset daily budget.
            state['daily_attempts']=spent+stats['attempts'];save(STATE,state)
            try:
                author=rss_items(get('https://note.com/'+id+'/rss',rules))
                for r in author:
                    if r['id']==id:observe(seen,r,today)
                verdict,r=rss_record(author,x,today);stats[verdict]+=1
                if r:
                    rows[id]=r;stats['accepted']+=1
                    if r['thumbnail']:stats['thumbnails']+=1
                if verdict=='unavailable' and tries.get(url,0)<1:tries[url]=tries.get(url,0)+1
                else:done.add(url);queue.pop(url,None)
            except Halt:raise
            except Exception as e:
                tries[url]=tries.get(url,0)+1
                if tries[url]>=2:done.add(url);queue.pop(url,None)
                errors.append('candidate '+type(e).__name__)
    except Exception as e:
        stopped=True;errors.append(str(e)[:120])
    data['debut_schema']=1
    data['debuts']=sorted(rows.values(),key=lambda r:(r['date'],r['time'],r['id']),reverse=True)
    data['debut_stats']=dict(engine_version=3,start=START,window_start=oldest,updated=now.isoformat(timespec='minutes'),total=len(rows),added=len(rows)-before,queued=len(queue),daily_attempts=spent+stats['attempts'],daily_limit=cap,stopped=stopped,errors=errors[:8],feed_ranges=feed_ranges,observed_creators=len(seen),**dict(stats))
    state.update(engine_version=3,last_day=today,last_slot=slot,daily_attempts=spent+stats['attempts'],halted=stopped,queue=list(queue.values()),done=sorted(done),tries=tries,observed=seen,feed_ranges=feed_ranges)
    for path,obj in [(PATH,data),(STATE,state)]:save(path,obj)
    print('DEBUT RESULTS',json.dumps(data['debut_stats'],ensure_ascii=False),flush=True)
if __name__=='__main__':main()
