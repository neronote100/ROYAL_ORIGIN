"""Respect robots, keep public metadata only, never treat RSS as complete history."""
import argparse, datetime as dt, email.utils, html, json, os, re, time, subprocess
import urllib.request as u, urllib.parse as p, urllib.robotparser as rp
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
JST=dt.timezone(dt.timedelta(hours=9))
UA='RoyalOrigin/1.0 (+https://github.com/neronote100/ROYAL_ORIGIN)'
ARTICLE=re.compile(r'https://note\.com/([A-Za-z0-9_]+)/n/(n[a-f0-9]+)')
KEYWORDS=('はじめてのnote','初めてのnote','初投稿','はじめまして','note始めました')
NEGATIVE=re.compile(r'(?:[2-9２-９]|[1-9][0-9])\s*(?:回目|本目|記事目)|再開|出戻り')
robots=None
def fetch(url, headers=None):
    global robots
    if p.urlsplit(url).hostname=='note.com':
        if robots is None:
            robots=rp.RobotFileParser('https://note.com/robots.txt')
            with u.urlopen(u.Request(robots.url,headers={'User-Agent':UA}),timeout=15) as response:
                robots.parse(response.read(200000).decode().splitlines())
        if not robots.can_fetch(UA,url): raise ValueError('robots disallowed')
        time.sleep(2)
    with u.urlopen(u.Request(url,headers={'User-Agent':UA,**(headers or {})}),timeout=20) as res:
        if p.urlsplit(res.url).hostname != p.urlsplit(url).hostname: raise ValueError('unexpected redirect')
        data=res.read(3000001)
        if len(data)>3000000: raise ValueError('response too large')
        return data
def parse_date(value):
    try: d=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    except ValueError: d=email.utils.parsedate_to_datetime(value)
    if d.tzinfo is None: d=d.replace(tzinfo=JST)
    d=d.astimezone(JST);return d.date().isoformat(),d.strftime('%H:%M')
def record(url,title,when,source,now):
    url=url.split('?')[0].rstrip('/')
    m=ARTICLE.fullmatch(url)
    if not m or not any(k in title.lower() for k in KEYWORDS) or NEGATIVE.search(title):return None
    d,t=parse_date(when)
    if d>now:return None
    return dict(id=m[1],name=m[1],date=d,time=t,url=url,status='candidate',source=source,added=now)
def rss(id,now):
    root=ET.fromstring(fetch('https://note.com/'+id+'/rss'))
    for item in root.findall('./channel/item'):
        title=item.findtext('title') or '';link=item.findtext('link') or '';published=item.findtext('pubDate')
        if published:
            r=record(link,title,published,'official_rss',now)
            if r and r['id']==id:yield r
def brave(day,keyword,now,key):
    d=dt.date.fromisoformat(day)
    query='site:note.com "'+keyword+'" after:'+str(d-dt.timedelta(days=1))+' before:'+str(d+dt.timedelta(days=1))
    params=p.urlencode({'q':query,'count':20,'search_lang':'jp','country':'JP','text_decorations':'false'})
    result=json.loads(fetch('https://api.search.brave.com/res/v1/web/search?'+params,{'Accept':'application/json','X-Subscription-Token':key}))
    for item in result.get('web',{}).get('results',[]):
        url=item.get('url','').split('?')[0].rstrip('/')
        if not ARTICLE.fullmatch(url):continue
        title=html.unescape(item.get('title',''))
        if NEGATIVE.search(title+' '+item.get('description','')):continue
        if not any(k in title.lower() for k in KEYWORDS):continue
        try:
            page=fetch(url).decode('utf-8','replace')
            match=re.search(r'"datePublished"\s*:\s*"([^"]+)"',page) or re.search(r'<meta[^>]+(?:property|name)=["\']article:published_time["\'][^>]+content=["\']([^"\']+)',page)
            if not match:continue
            r=record(url,title,match[1],'public_search',now)
            if r and r['date']==day:yield r
        except (ValueError,OSError) as exc: print('article skipped:',type(exc).__name__)
        time.sleep(1)
def merge(records,new,exclude):
    by={r['id']:r for r in records if r['id'] not in exclude}
    for r in new:
        if r['id'] in exclude:continue
        old=by.get(r['id'])
        if not old or (old['status']=='candidate' and (r['date'],r['time'])<(old['date'],old.get('time',''))):by[r['id']]=r
    return sorted(by.values(),key=lambda r:(r['date'],r.get('time',''),r['id']))
def progress(pct,message,state='running'):
    issue=os.environ.get('ORIGIN_ISSUE','')
    print(f'{pct}% {message}',flush=True)
    if issue.isdigit() and os.environ.get('GH_TOKEN'):
        body=f'<!-- ROYAL_ORIGIN_PROGRESS {pct} {state} -->\n{message}'
        subprocess.run(['gh','issue','comment',issue,'--body',body],check=True,timeout=30)

def requested_days(first,last,today):
    a=dt.date.fromisoformat(first);b=dt.date.fromisoformat(last or first)
    if a>b or b>dt.date.fromisoformat(today) or (b-a).days>2:
        raise ValueError('range must be within 3 days and not in future')
    return [str(a+dt.timedelta(days=i)) for i in range((b-a).days+1)]

def tag_rss(tag,now,days):
    url='https://note.com/hashtag/'+p.quote(tag,safe='')+'/rss'
    root=ET.fromstring(fetch(url))
    if root.tag!='rss':raise ValueError('not RSS')
    for item in root.findall('./channel/item'):
        published=item.findtext('pubDate')
        if published:
            r=record(item.findtext('link') or '',item.findtext('title') or '',published,'tag_rss',now)
            if r and r['date'] in days:yield r

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--date',default='');ap.add_argument('--end',default='');args=ap.parse_args()
    now=dt.datetime.now(JST);today=now.date().isoformat()
    target=ROOT/'site/data/catalog.json';data=json.loads(target.read_text())
    config=json.loads((ROOT/'engine/config.json').read_text())
    exclude=set(config.get('exclude',[]));new=[];errors=[]
    issue=os.environ.get('ORIGIN_ISSUE','')
    cursor=data.get('backfill_cursor','2026-08-25')
    search_days=requested_days(args.date,args.end,today) if args.date else list(dict.fromkeys([today,str(now.date()-dt.timedelta(days=1)),cursor]))
    if issue and sum(1 for h in data.get('history',[]) if h.get('issue') and h.get('at','').startswith(today))>=3:
        progress(0,'本日の公開調査上限（3件）に達しました。','rejected')
        raise SystemExit(2)
    progress(10,'受付済み。対象日: '+', '.join(search_days))
    progress(25,'公開RSSと利用可能な検索サービスから候補を収集中。')
    tag_success=0
    for tag in ('はじめてのnote','初投稿','自己紹介'):
        try:
            new.extend(tag_rss(tag,today,search_days));tag_success+=1
        except Exception as exc:errors.append('タグRSS '+tag+': '+type(exc).__name__)
    for id in config.get('rss_ids',[])[:10]:
        if not re.fullmatch(r'[A-Za-z0-9_]+',id):continue
        try:new.extend(r for r in rss(id,today) if r['date'] in search_days)
        except Exception as exc:errors.append('RSS '+id+': '+type(exc).__name__)
    key=os.environ.get('BRAVE_SEARCH_API_KEY','')
    if key:
        for d in search_days:
            try:
                dt.date.fromisoformat(d)
                for keyword in KEYWORDS[:2]:
                    new.extend(brave(d,keyword,today,key));time.sleep(2)
            except Exception as exc:errors.append('検索 '+d+': '+type(exc).__name__);break
        if not errors and not args.date:data['backfill_cursor']=str(dt.date.fromisoformat(cursor)-dt.timedelta(days=1))
    progress(65,f'収集した候補 {len(new)}件。既存記録との照合・重複排除中。')
    before={r['id'] for r in data['records']}
    data['records']=merge(data['records'],new,exclude)
    added=len({r['id'] for r in data['records']}-before)
    status=('外部検索＋RSS' if key else '限定調査: RSSのみ（外部検索キー未設定・過去日網羅不可）')+' / タグRSS成功 '+str(tag_success)+'/3'+(' / エラー: '+' / '.join(errors) if errors else '')
    data['updated']=now.isoformat(timespec='minutes');data['note']=status
    data['history']=([dict(at=data['updated'],added=added,status=status,days=search_days,issue=issue or None,limited=bool(errors or not key))]+data.get('history',[]))[:90]
    temp=target.with_suffix('.tmp');temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');temp.replace(target)
    progress(80,f'照合結果: 新規 {added}件。データ生成完了。'+status)
    print(status, 'added=',added)
if __name__=='__main__':main()
