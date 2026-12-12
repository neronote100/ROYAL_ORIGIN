"""Daily bounded public RSS/sitemap discovery; no archive/API crawling."""
import datetime as dt, gzip, json, re, time, urllib.request as u, urllib.parse as p, xml.etree.ElementTree as ET
from pathlib import Path
from collect import record, parse_date, merge, ARTICLE, JST, UA
ROOT=Path(__file__).resolve().parents[1]
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'
BASE='https://note.com'
MAX=3_000_000
class Halt(Exception):pass
class NoRedirect(u.HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):raise Halt('redirect refused')
opener=u.build_opener(NoRedirect())
def fetch(url,limit=MAX):
    if p.urlsplit(url).scheme!='https' or p.urlsplit(url).hostname!='note.com':raise ValueError('invalid host')
    time.sleep(2)
    try:
        with opener.open(u.Request(url,headers={'User-Agent':UA}),timeout=15) as r:
            b=r.read(limit+1)
            if len(b)>limit:raise ValueError('response size limit')
            return b
    except u.HTTPError as e:
        if e.code in (403,429,503):raise Halt('note access limited: '+str(e.code))
        raise
def rules_for(lines):
    groups=[];agents=[];rules=[];started=False
    for raw in lines:
        line=raw.split('#',1)[0].strip()
        if ':' not in line:continue
        k,v=map(str.strip,line.split(':',1));k=k.lower()
        if k=='user-agent':
            if started:groups.append((agents,rules));agents=[];rules=[];started=False
            agents.append(v.lower())
        elif k in ('allow','disallow') and agents:
            started=True
            if v:rules.append((k,v))
    if agents:groups.append((agents,rules))
    token=UA.split('/')[0].lower()
    matched=[(len(a),r) for aa,r in groups for a in aa if a!='*' and a in token]
    if matched:
        best=max(x[0] for x in matched);return [r for n,rr in matched if n==best for r in rr]
    return [r for aa,rr in groups if '*' in aa for r in rr]
def allowed(url,rules):
    path=p.unquote(p.urlsplit(url).path)
    if re.search(r'/archives(?:/|$)|^/api(?:/|$)',path):return False
    path=p.urlsplit(url).path+('?' + p.urlsplit(url).query if p.urlsplit(url).query else '')
    matches=[]
    for typ,pat in rules:
        end=pat.endswith('$');raw=pat[:-1] if end else pat
        if re.match('^'+re.escape(raw).replace(r'\*','.*')+('$' if end else ''),path):
            matches.append((len(raw.replace('*','')),typ=='allow'))
    return max(matches,default=(0,True))[1]
def get(url,rules,limit=MAX):
    if not allowed(url,rules):raise ValueError('robots disallowed')
    return fetch(url,limit)
def feed(url,rules,today):
    root=ET.fromstring(get(url,rules))
    if root.tag!='rss':raise ValueError('invalid RSS')
    for item in root.findall('./channel/item'):
        title=item.findtext('title') or '';link=item.findtext('link') or '';published=item.findtext('pubDate')
        if published:
            try:
                r=record(link,title,published,'daily_rss',today)
                if r:yield r
            except (ValueError,TypeError):continue
def sample_sitemap(rules,cursor,excluded):
    index=BASE+'/sitemaps/production/note.com/sitemap.xml.gz'
    import io
    with gzip.GzipFile(fileobj=io.BytesIO(get(index,rules,500_000))) as z:
        xml=z.read(1_000_001)
    if len(xml)>1_000_000:raise ValueError('index too large')
    root=ET.fromstring(xml)
    links=[e.findtext(NS+'loc') for e in root]
    links=[x for x in links if x and p.urlsplit(x).hostname=='note.com' and re.fullmatch(r'notes\d*\.xml\.gz',p.urlsplit(x).path.rsplit('/',1)[-1])]
    if not links:return [],cursor
    url=links[cursor%len(links)]
    # Download at most one published shard; parse only the first 256 KiB.
    with gzip.GzipFile(fileobj=io.BytesIO(get(url,rules,2_000_000))) as z:chunk=z.read(256*1024)
    parser=ET.XMLPullParser(events=('end',));parser.feed(chunk)
    ids=[]
    for _,e in parser.read_events():
        if e.tag!=NS+'url':continue
        match=ARTICLE.fullmatch(e.findtext(NS+'loc') or '')
        if match and match[1] not in excluded and match[1] not in ids:ids.append(match[1])
    return ids,cursor+1
def main():
    now=dt.datetime.now(JST);today=now.date().isoformat()
    path=ROOT/'site/data/catalog.json';data=json.loads(path.read_text())
    cfg=json.loads((ROOT/'engine/config.json').read_text());daily=data.setdefault('daily',{})
    if daily.get('last_day')==today:
        print('Already collected today; no note requests.');return
    excluded=set(cfg.get('exclude',[]));data['royal_members']=[m for m in data.get('royal_members',[]) if m['id'] not in excluded]
    checked=set(daily.get('member_checked',[]));seen=set(daily.get('seen',[]));records=data['records'];known={r['id'] for r in records};new=[];errors=[];tag_ok=0;member_attempts=0;discovery_attempts=0;stopped=False
    crown={m['id']:m for m in data.get('royal_members',[])}
    print('10% robots and daily budget check',flush=True)
    try:
        lines=fetch(BASE+'/robots.txt',200_000).decode().splitlines()
        rules=rules_for(lines)
        if not rules:raise Halt('robots rules unavailable')
        print('25% tag RSS',flush=True)
        for tag in cfg.get('tag_rss',[])[:3]:
            try:
                new.extend(feed(BASE+'/hashtag/'+p.quote(tag,safe='')+'/rss',rules,today));tag_ok+=1
            except Halt:raise
            except Exception as e:errors.append('tag '+type(e).__name__)
        print('45% priority member RSS',flush=True)
        pending=[m for m in crown.values() if m['id'] not in checked and m['id'] not in known and m['id'] not in excluded]
        for member in pending[:min(12,int(cfg.get('member_daily_limit',12)))]:
            id=member['id'];member_attempts+=1
            try:
                rr=[r for r in feed(BASE+'/'+id+'/rss',rules,today) if r['id']==id]
                new.extend(rr);checked.add(id)
                member['status']='candidate_found' if rr else 'needs_manual'
            except Halt:raise
            except Exception as e:errors.append('member '+type(e).__name__)
        print('65% sitemap candidate sample',flush=True)
        try:
            ids,cursor=sample_sitemap(rules,daily.get('shard_cursor',0),known|seen|excluded|set(crown)|{r['id'] for r in new})
            daily['shard_cursor']=cursor
            for id in ids[:min(5,int(cfg.get('discovery_daily_limit',5)))]:
                discovery_attempts+=1
                try:
                    rr=[r for r in feed(BASE+'/'+id+'/rss',rules,today) if r['id']==id]
                    new.extend(rr);seen.add(id)
                except Halt:raise
                except Exception as e:errors.append('discovery '+type(e).__name__)
        except Halt:raise
        except Exception as e:errors.append('sitemap '+type(e).__name__)
    except Exception as e:
        stopped=True;errors.append(str(e)[:160])
    print('80% merge and save',flush=True)
    for r in new:
        if r['id'] in crown:r['name']=crown[r['id']]['name'];r['royal']=True
    data['records']=merge(records,new,excluded)
    for r in data['records']:r['royal']=r['id'] in crown
    found={r['id'] for r in data['records']}
    for member in crown.values():
        if member['id'] in found:member['status']='candidate_found'
    added=len(found-known)
    daily.update(last_day=today,member_checked=sorted(checked),seen=sorted(seen),last_attempts=member_attempts+discovery_attempts,stopped=stopped)
    status=f'日次収集：タグRSS {tag_ok}/3、城下町調査 {member_attempts}件、一般候補調査 {discovery_attempts}件'+(' / 一部未完了・停止: '+'; '.join(errors) if errors else '')
    data['updated']=now.isoformat(timespec='minutes');data['note']=status
    data['history']=([dict(at=data['updated'],added=added,status=status,limited=True)]+data.get('history',[]))[:90]
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
    print('90% saved; new candidates',added,flush=True)
if __name__=='__main__':main()
