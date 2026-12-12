"""Town-first discovery. Persist independently checked public metadata only."""
import datetime as dt, json, os, re, html, urllib.parse as p, urllib.request as u
from collections import Counter
from html.parser import HTMLParser
from daily import ROOT, JST, UA, Halt, fetch, get, rules_for, feed, opener, ARTICLE, parse_date
from collect import NEGATIVE
PATH=ROOT/'site/data/catalog.json'
STATE=ROOT/'engine/sync_state.json'
MARKERS=re.compile(r'はじめての\s*note|初めての\s*note|初投稿|はじめまして|初めまして|自己紹介|noteを?(?:始め|はじめ)|noteデビュー',re.I)
class Meta(HTMLParser):
    def __init__(self):
        super().__init__();self.meta={};self.text=[]
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta':
            k=a.get('property') or a.get('name') or a.get('itemprop')
            if k and a.get('content'):self.meta[k]=a['content']
    def handle_data(self,s):
        self.text.append(s)
def metadata(page):
    m=Meta();m.feed(page);return m
def public_article(page,url,target,today):
    m=metadata(page);title=m.meta.get('og:title','')
    published=m.meta.get('article:published_time') or m.meta.get('datePublished')
    if not published:
        vals=set(re.findall(r'"datePublished"\s*:\s*"([^"]+)"',page))
        if len(vals)==1:published=vals.pop()
    if not published or not title:return None
    try:day,clock=parse_date(published)
    except (ValueError,TypeError):return None
    if day!=target or day>today:return None
    # note og:title is typically "article title｜creator"; do not match author suffix.
    article_title=title.rsplit('｜',1)[0] if '｜' in title else title
    if not MARKERS.search(article_title) or NEGATIVE.search(article_title):return None
    match=ARTICLE.fullmatch(url)
    if not match:return None
    return dict(id=match[1],name=match[1],date=day,time=clock,title=article_title,url=url,status='candidate',royal=False,source='public_article_verified',followers=None,added=today,evidence='公開記事の日付と初投稿・自己紹介の表現を確認。最古投稿とは未確定。')
def profile(page,id):
    m=metadata(page);title=m.meta.get('og:title','')
    name=title.rsplit('｜note',1)[0].strip() if title.endswith('｜note') else id
    # Use a unique explicit count, not a list of follower identities, or a rounded estimate.
    vals=set()
    for v in re.findall(r'(?:"(?:followerCount|followersCount|follower_count|followers_count)"|(?<![\w])(?:followerCount|followersCount|follower_count|followers_count))\s*:\s*([0-9]+)(?![\d.])',page):
        vals.add(int(v))
    # Public rendered labels, where present. Exclude scripts from this fallback.
    visible=re.sub(r'<(?:script|style)\b[^>]*>.*?</(?:script|style)>',' ',page,flags=re.I|re.S)
    text=' '.join(metadata(visible).text)
    for v in re.findall(r'(?<![\d.,万千])([0-9][0-9,]*)\s*フォロワー(?![ぁ-んァ-ヶ一-龯])',text):
        vals.add(int(v.replace(',','')))
    return name, next(iter(vals)) if len(vals)==1 else None
def search(day,key,variant):
    # 1 credit, no generated answer, no raw content, no live extract.
    date=dt.date.fromisoformat(day)
    kw=['はじめてのnote 初投稿','自己紹介 はじめまして note'][variant%2]
    payload=dict(query=f'site:note.com {day} {kw}',search_depth='basic',max_results=10,include_domains=['note.com'],start_date=str(date-dt.timedelta(days=1)),end_date=str(date+dt.timedelta(days=1)),include_answer=False,include_raw_content=False,auto_parameters=False,include_usage=True)
    req=u.Request('https://api.tavily.com/search',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','User-Agent':UA})
    with opener.open(req,timeout=25) as r:
        j=json.loads(r.read(1_000_000))
    return [x['url'].split('?')[0].rstrip('/') for x in j.get('results',[]) if isinstance(x.get('url'),str)]
def valid_seed(x,days,exclude):
    m=ARTICLE.fullmatch(x.get('url',''))
    return bool(m and m[1] not in exclude and x.get('day') in days)
def main():
    now=dt.datetime.now(JST);today=now.date().isoformat()
    d=json.loads(PATH.read_text());cfg=json.loads((ROOT/'engine/config.json').read_text())
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    if state.get('last_day')==today:
        print('Sync already ran today; no requests.');return
    days=sorted({r['date'] for r in d['records'] if r['id'] in cfg['allowed_ids']})
    exclude=set(cfg['allowed_ids'])|set(cfg.get('exclude',[]))
    candidates={r['id']:r for r in d.get('sync_candidates',[]) if r['id'] not in exclude and r['date'] in days}
    queue={x['url']:x for x in state.get('queue',[]) if valid_seed(x,days,exclude)}
    done=set(state.get('done',[]));tries=state.get('tries',{});date_queries=state.get('date_queries',{})
    for x in json.loads((ROOT/'engine/sync_seeds.json').read_text()):
        if valid_seed(x,days,exclude) and x['url'] not in done:queue.setdefault(x['url'],x)
    key=os.environ.get('TAVILY_API_KEY','')
    # Explicit opt-in: use only a free account, with pay-as-you-go disabled.
    enabled=bool(key and os.environ.get('TAVILY_FREE_ONLY')=='true')
    month=today[:7];usage=state.get('usage',{}) if state.get('month')==month else {'attempts':0}
    errors=[];attempts=0;verified=0;profile_attempts=0;before=len(candidates);rss_ok=0;stopped=False
    if enabled:
        for day in sorted(days,key=lambda x:(date_queries.get(x,0),x))[:4]:
            if usage.get('attempts',0)>=120:break
            # Count attempted requests, even if they fail.
            usage['attempts']=usage.get('attempts',0)+1
            try:
                for url in search(day,key,date_queries.get(day,0)):
                    x=dict(day=day,url=url,source='tavily_url')
                    if valid_seed(x,days,exclude) and url not in done:queue.setdefault(url,x)
                date_queries[day]=date_queries.get(day,0)+1
            except Exception as e:
                errors.append('Tavily '+type(e).__name__);break
    try:
        rules=rules_for(fetch('https://note.com/robots.txt',200_000).decode().splitlines())
        if not rules:raise Halt('robots rules unavailable')
        for tag in ('はじめてのnote','初投稿','自己紹介'):
            try:
                for r in feed('https://note.com/hashtag/'+p.quote(tag,safe='')+'/rss',rules,today):
                    if r['date'] in days and r['id'] not in exclude and r['url'] not in done:
                        queue.setdefault(r['url'],dict(day=r['date'],url=r['url'],source='rss'))
                rss_ok+=1
            except Halt:raise
            except Exception as e:errors.append('RSS '+type(e).__name__)
        # Prefer dates with no confirmed evidence; take at most one queued item per date per round.
        perday=Counter(r['date'] for r in candidates.values())
        byday={}
        for x in queue.values():byday.setdefault(x['day'],[]).append(x)
        order=[]
        while byday and len(order)<8:
            for day in sorted(byday,key=lambda x:(perday[x],x)):
                if len(order)>=8:break
                order.append(byday[day].pop(0))
                if not byday[day]:del byday[day]
        for x in order:
            url=x['url'];id=ARTICLE.fullmatch(url)[1]
            if id in candidates:
                done.add(url);queue.pop(url,None);continue
            attempts+=1
            try:
                page=get(url,rules,3_000_000).decode('utf-8','replace')
                r=public_article(page,url,x['day'],today)
                done.add(url);queue.pop(url,None)
                if r:
                    candidates[id]=r;verified+=1
            except Halt:raise
            except Exception as e:
                tries[url]=tries.get(url,0)+1
                if tries[url]>=2:done.add(url);queue.pop(url,None)
                errors.append('article '+type(e).__name__)
        # New or stale counts first. Do not re-fetch a failed profile more often than weekly.
        cutoff=str(now.date()-dt.timedelta(days=7))
        due=sorted((r for r in candidates.values() if not r.get('followers_attempted') or r['followers_attempted']<cutoff),key=lambda r:(r.get('followers_attempted',''),r['date'],r['id']))
        for r in due[:8]:
            profile_attempts+=1
            try:
                name,n=profile(get('https://note.com/'+r['id'],rules,3_000_000).decode('utf-8','replace'),r['id'])
                r['name']=name
                if n is not None:r['followers']=n;r['followers_at']=today;r['followers_url']='https://note.com/'+r['id']
                r['followers_attempted']=today
            except Halt:raise
            except Exception as e:
                r['followers_attempted']=today;errors.append('profile '+type(e).__name__)
    except Exception as e:
        stopped=True;errors.append(str(e)[:100])
    rows=sorted(candidates.values(),key=lambda r:(r['followers'] is None,-(r['followers'] or 0),r['date'],r['id']))
    d['sync_candidates']=rows
    d['sync_stats']=dict(target_days=len(days),found_days=len({r['date'] for r in rows}),candidates=len(rows),ranked=sum(r['followers'] is not None for r in rows),queued=len(queue),searched_days=len([x for x in days if date_queries.get(x,0)]),api_enabled=enabled,updated=now.isoformat(timespec='minutes'),rss_ok=rss_ok,article_attempts=attempts,profile_attempts=profile_attempts,stopped=stopped,errors=errors[:8])
    state.update(last_day=today,month=month,usage=usage,queue=list(queue.values()),done=sorted(done),tries=tries,date_queries=date_queries)
    for path,obj in [(PATH,d),(STATE,state)]:
        tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
    print('SYNC RESULTS',json.dumps(d['sync_stats'],ensure_ascii=False), 'added',len(rows)-before,'verified',verified,flush=True)
if __name__=='__main__':main()
