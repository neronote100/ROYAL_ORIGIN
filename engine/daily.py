"""Daily bounded public RSS/sitemap discovery; no archive/API crawling."""
import datetime as dt, gzip, json, re, time, urllib.request as u, urllib.parse as p, xml.etree.ElementTree as ET
from pathlib import Path
from email.utils import parsedate_to_datetime
from collect import record, parse_date, merge, ARTICLE, JST, UA
ROOT=Path(__file__).resolve().parents[1]
NS='{http://www.sitemaps.org/schemas/sitemap/0.9}'
BASE='https://note.com'
MAX=3_000_000
def retry_time(header):
    """Respect either Retry-After syntax, including waits beyond midnight JST."""
    if not header:
        return None
    try:
        value = header.strip()
        if value.isdecimal():
            until = dt.datetime.now(JST) + dt.timedelta(seconds=int(value))
        else:
            until = parsedate_to_datetime(value)
            if until.tzinfo is None:
                until = until.replace(tzinfo=dt.timezone.utc)
        return until.astimezone(JST).isoformat()
    except (OverflowError, ValueError, TypeError):
        return None


def delayed(data, now):
    until = data.get('note_retry_after')
    if not until:
        return False
    if now < dt.datetime.fromisoformat(until):
        print('Retry-After still in effect; no note requests.', flush=True)
        return True
    data.pop('note_retry_after')
    return False


class Halt(Exception):
    def __init__(self, message, retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after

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
        delay = retry_time((e.headers or {}).get('Retry-After'))
        if e.code in (401,403,429,503) or delay:
            raise Halt('note access limited: '+str(e.code), delay) from None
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
    if not allowed(url,rules):raise Halt('robots disallowed')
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
def scope_catalog(data,cfg):
    ids=set(cfg['allowed_ids'])-set(cfg.get('exclude',[]))
    data['royal_members']=[m for m in data.get('royal_members',[]) if m['id'] in ids]
    data['records']=[r for r in data.get('records',[]) if r['id'] in ids]
    data['daily']['member_checked']=[x for x in data['daily'].get('member_checked',[]) if x in ids]
    data['daily']['seen']=[]
    data['scope']=cfg['scope']
    return ids

def member_feed(id,rules,today):
    if not re.fullmatch(r'[A-Za-z0-9_]+',id):raise ValueError('invalid ID')
    root=ET.fromstring(get(BASE+'/'+id+'/rss',rules))
    if root.tag!='rss':raise ValueError('invalid RSS')
    rows=[]
    for item in root.findall('./channel/item'):
        url=item.findtext('link') or '';m=ARTICLE.fullmatch(url)
        published=item.findtext('pubDate')
        if not m or m[1]!=id or not published:continue
        try:
            day,clock=parse_date(published)
            if day<=today:rows.append((day,clock,url,item.findtext('title') or '',published))
        except (ValueError,TypeError):continue
    rows.sort()
    if not rows:return None,None
    day,clock,url,title,published=rows[0]
    observed={'observed_date':day,'observed_url':url}
    return observed,record(url,title,published,'member_rss',today)

def main():
    now=dt.datetime.now(JST);today=now.date().isoformat()
    path=ROOT/'site/data/catalog.json';data=json.loads(path.read_text())
    cfg=json.loads((ROOT/'engine/config.json').read_text());daily=data.setdefault('daily',{})
    if delayed(data, now):return
    ids=scope_catalog(data,cfg)
    if daily.get('last_day')==today:
        print('Already collected today; no note requests.');return
    checked=set(daily.get('member_checked',[]));records=data['records'];known={r['id'] for r in records};new=[];errors=[];attempts=0;stopped=False
    crown={m['id']:m for m in data['royal_members']}
    pending=[m for m in crown.values() if m['id'] in ids and m['id'] not in checked and m['id'] not in known]
    print('10% scope and daily budget check',flush=True)
    try:
        if pending:
            lines=fetch(BASE+'/robots.txt',200_000).decode().splitlines()
            rules=rules_for(lines)
            if not rules:raise Halt('robots rules unavailable')
            for member in pending[:min(12,int(cfg.get('member_daily_limit',12)))]:
                id=member['id'];attempts+=1
                try:
                    observed,r=member_feed(id,rules,today)
                    if observed and (not member.get('observed_date') or observed['observed_date']<member['observed_date']):
                        member.update(observed)
                    if r and (not member.get('observed_date') or r['date']<=member['observed_date']):
                        r['name']=member['name'];r['royal']=True;new.append(r)
                    checked.add(id)
                    member['status']='candidate_found' if r and r in new else 'needs_manual'
                    print('member RSS checked',attempts,flush=True)
                except Halt:raise
                except Exception as e:errors.append('member '+type(e).__name__)
    except Exception as e:
        if isinstance(e, Halt) and e.retry_after:
            data['note_retry_after'] = e.retry_after
        stopped=True;errors.append(str(e)[:160])
    data['records']=merge(records,new,set())
    data['records']=[r for r in data['records'] if r['id'] in ids]
    for r in data['records']:r['royal']=True
    found={r['id'] for r in data['records']}
    for member in crown.values():
        if member['id'] in found:member['status']='candidate_found'
    added=len(found-known)
    daily.update(last_day=today,member_checked=sorted(checked),last_attempts=attempts,stopped=stopped)
    status=f'指定メンバー限定：対象 {len(ids)}件、RSS調査 {attempts}件、追加候補 {added}件'+(' / 一部未完了・停止: '+'; '.join(errors) if errors else '')
    data['updated']=now.isoformat(timespec='minutes');data['note']=status
    data['history']=([dict(at=data['updated'],added=added,status=status,limited=True)]+data.get('history',[]))[:90]
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');tmp.replace(path)
    print('90% saved; new candidates',added,flush=True)
if __name__=='__main__':main()
