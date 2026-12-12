"""Bounded historical discovery via an explicitly free, authorized search provider.
Known catalog rows are a benchmark/duplicate check, never search input.
"""
import argparse, datetime as dt, json, os, re, subprocess, urllib.parse as p, urllib.request as u
from collections import Counter
from html.parser import HTMLParser
from daily import ROOT,JST,ARTICLE,UA,Halt,fetch,get,rules_for,delayed,parse_date,opener
from debut import image_url,save
from sync import MARKERS
from collect import NEGATIVE
PATH=ROOT/'site/data/catalog.json'
STATE=ROOT/'engine/historical_state.json'
TAG='はじめてのnote'
MAX_SEARCH=4
MAX_ARTICLE=4
MONTH_LIMIT=120
class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.meta={};self.tag=False;self.anchor=None
    def handle_starttag(self,tag,attrs):
        a=dict(attrs)
        if tag=='meta':
            k=a.get('property') or a.get('name') or a.get('itemprop')
            if k and a.get('content'):self.meta.setdefault(k,[]).append(a['content'])
            if k=='article:tag' and a.get('content','').lstrip('#')==TAG:self.tag=True
        if tag=='a':
            href=p.urlsplit(p.urljoin('https://note.com/',a.get('href','')))
            path=p.unquote(href.path).rstrip('/')
            self.anchor=[] if href.scheme=='https' and href.hostname=='note.com' and path in ('/hashtag/'+TAG,'/contest/'+TAG) else None
    def handle_data(self,data):
        if self.anchor is not None:self.anchor.append(data)
    def handle_endtag(self,tag):
        if tag=='a' and self.anchor is not None:
            if ''.join(self.anchor).strip() in ('#'+TAG,TAG):self.tag=True
            self.anchor=None
def article(page,url,day,today):
    m=ARTICLE.fullmatch(url)
    if not m:return None
    h=Page();h.feed(page)
    def unique(k):
        v=set(h.meta.get(k,[]));return next(iter(v)) if len(v)==1 else None
    title=unique('og:title')
    published=unique('article:published_time') or unique('datePublished')
    if not published:
        vals=set(re.findall(r'"datePublished"\s*:\s*"([^"]+)"',page))
        if len(vals)==1:published=vals.pop()
    if not title or not published or not h.tag:return None
    try:d,t=parse_date(published)
    except (ValueError,TypeError,AttributeError):return None
    if d!=day or d>today:return None
    # OG title may include the public author as a suffix.
    name=m[1]
    if '｜' in title:title,name=title.rsplit('｜',1)
    if not MARKERS.search(title) or NEGATIVE.search(title) or re.search(r'復帰|再投稿|再スタート|振り返り|第[2-9２-９]部',title):return None
    return dict(id=m[1],name=name.strip() or m[1],date=d,time=t,title=title,url=url,status='candidate',royal=False,source='historical_search_verified',tags=[TAG],thumbnail=image_url(unique('og:image')),followers=None,checked=today,added=today,evidence='公開記事の投稿日、対象タグへの公開リンクまたはarticle:tag、初投稿の表現を照合。最古投稿・削除非公開履歴は未確認。')
def target_days(data,cfg):
    ids=set(cfg['allowed_ids'])-set(cfg.get('exclude',[]))
    return sorted({r['date'] for r in data['records'] if r['id'] in ids})
def plan(days,rounds,counts,limit=MAX_SEARCH):
    return sorted(days,key=lambda d:(rounds.get(d,0),counts.get(d,0),d))[:limit]
def query(day,variant):
    date=dt.date.fromisoformat(day)
    jp=f'{date.year}年{date.month}月{date.day}日'
    return [f'site:note.com "{TAG}" "{jp}"',f'site:note.com "{TAG}" "{day}"',f'site:note.com "{TAG}" "{jp}" 自己紹介'][variant%3]
def search(day,variant,key):
    date=dt.date.fromisoformat(day)
    payload=dict(query=query(day,variant),search_depth='basic',max_results=15,include_domains=['note.com'],start_date=str(date-dt.timedelta(days=1)),end_date=str(date+dt.timedelta(days=1)),include_answer=False,include_raw_content=False,auto_parameters=False,include_usage=True)
    req=u.Request('https://api.tavily.com/search',data=json.dumps(payload).encode(),headers={'Authorization':'Bearer '+key,'Content-Type':'application/json','User-Agent':UA})
    with opener.open(req,timeout=25) as r:
        raw=r.read(1_000_001)
        if len(raw)>1_000_000:raise ValueError('search response size')
        data=json.loads(raw)
    return sorted({x['url'].split('?')[0].rstrip('/') for x in data.get('results',[]) if isinstance(x,dict) and isinstance(x.get('url'),str) and ARTICLE.fullmatch(x['url'].split('?')[0].rstrip('/'))})
def run(data,state,cfg,now,searcher=None,reader=None,checkpoint=lambda:None,benchmark=False):
    today=now.date().isoformat();month=today[:7];days=target_days(data,cfg)
    known={r['id']:r for r in data.get('sync_candidates',[])}
    expected={(r['date'],r['url']) for r in known.values()}
    exclude=set(cfg['allowed_ids'])|set(cfg.get('exclude',[]))
    rounds=state.setdefault('rounds',{});queue=state.setdefault('queue',{});done=set(state.get('done',[]))
    counts=Counter(r['date'] for r in known.values())
    if state.get('month')!=month:state.update(month=month,monthly_search=0)
    if state.get('day')!=today:
        state.pop('reserved',None)
        state.update(day=today,daily_search=0,daily_article=0,halted=False)
    report=dict(date=today,provider_ready=bool(searcher),queries=0,search_urls=0,rediscovered=0,verified_rediscovered=0,added=0,verified=0,checked=0,errors=[],target_days=len(days),searched=[],matches=[],new_ids=[],halted=False)
    if state.get('halted') or state.get('reserved'):
        report['halted']=True;return report
    if not searcher:return report
    remaining=min(MAX_SEARCH-state['daily_search'],MONTH_LIMIT-state['monthly_search'])
    chosen=([d for d in ('2026-08-25','2025-08-01') if d in days] if benchmark else plan(days,rounds,counts))[:max(0,remaining)]
    for day in chosen:
        state['daily_search']+=1;state['monthly_search']+=1;state['reserved']='search';checkpoint()
        report['queries']+=1;report['searched'].append(day)
        try:urls=searcher(day,rounds.get(day,0));rounds[day]=rounds.get(day,0)+1
        except Exception as e:
            report['errors'].append('search '+type(e).__name__);state['halted']=True;break
        finally:state.pop('reserved',None)
        for url in urls:
            match=ARTICLE.fullmatch(url)
            if not match or match[1] in exclude:continue
            report['search_urls']+=1
            if (day,url) in expected:
                report['rediscovered']+=1;report['matches'].append(url)
            task=day+'|'+url
            if task not in done and (match[1] not in known or benchmark):queue.setdefault(task,day)
        checkpoint()
    if not state.get('halted') and reader:
        for task,day in sorted(queue.items(),key=lambda x:(not (benchmark and (x[1],x[0].split('|',1)[-1]) in expected),counts[x[1]],x[1],x[0]))[:max(0,MAX_ARTICLE-state['daily_article'])]:
            url=task.split('|',1)[-1]
            if ARTICLE.fullmatch(url)[1] in known and not benchmark:
                queue.pop(task,None);done.add(task);continue
            state['daily_article']+=1;state['reserved']='article';checkpoint()
            report['checked']+=1
            try:
                r=article(reader(url),url,day,today)
                if r:
                    report['verified']+=1
                    if (day,url) in expected:report['verified_rediscovered']+=1
                    if r['id'] not in known:
                        known[r['id']]=r;counts[day]+=1;report['added']+=1;report['new_ids'].append(r['id'])
                        data['sync_candidates']=sorted(known.values(),key=lambda r:(r['date'],r.get('time',''),r['id']))
                # Unconfirmed data is not published; record checked URL separately.
                done.add(task);queue.pop(task,None)
            except Halt as e:
                state['halted']=True;report['errors'].append(str(e))
                data.setdefault('daily',{}).update(last_day=today,stopped=True)
                if e.retry_after:data['note_retry_after']=e.retry_after
                break
            except Exception as e:
                report['errors'].append('article '+type(e).__name__)
            finally:state.pop('reserved',None)
            state['done']=sorted(done);checkpoint()
    state['done']=sorted(done);report['halted']=state.get('halted',False)
    report['queued']=len(queue);report['covered_days']=len({r['date'] for r in known.values()})
    data['sync_candidates']=sorted(known.values(),key=lambda r:(r['date'],r.get('time',''),r['id']))
    data.setdefault('sync_stats',{}).update(candidates=len(known),found_days=report['covered_days'],covered_members=sum(1 for r in data['records'] if counts[r['date']]),historical_last=report)
    state['last_report']=report;checkpoint();return report
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--checkpoint',action='store_true');ap.add_argument('--benchmark',action='store_true');args=ap.parse_args()
    now=dt.datetime.now(JST);data=json.loads(PATH.read_text());cfg=json.loads((ROOT/'engine/config.json').read_text())
    state=json.loads(STATE.read_text()) if STATE.exists() else {}
    key=os.environ.get('TAVILY_API_KEY','')
    enabled=bool(key and os.environ.get('TAVILY_FREE_ONLY')=='true')
    print('HISTORICAL PROVIDER',json.dumps({'key_present':bool(key),'free_only_confirmed':os.environ.get('TAVILY_FREE_ONLY')=='true','enabled':enabled}),flush=True)
    if not enabled:return
    if delayed(data,now) or (data.get('daily',{}).get('last_day')==now.date().isoformat() and data['daily'].get('stopped')):return
    debut_state=json.loads((ROOT/'engine/debut_state.json').read_text())
    if debut_state.get('last_day')==now.date().isoformat() and debut_state.get('halted'):return
    rules=None
    def reader(url):
        nonlocal rules
        if rules is None:
            rules=rules_for(fetch('https://note.com/robots.txt',200000).decode().splitlines())
            if not rules:raise Halt('robots rules unavailable')
        return get(url,rules).decode('utf-8','replace')
    def persist():
        if args.benchmark:return
        save(STATE,state);save(PATH,data)
        if args.checkpoint:subprocess.run(['bash','.github/save-origin.sh','Historical search checkpoint'],check=True,timeout=40,cwd=ROOT)
    report=run(data,state if not args.benchmark else {},cfg,now,lambda day,v:search(day,v,key),reader,persist,args.benchmark)
    print('HISTORICAL RESULTS',json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':main()
