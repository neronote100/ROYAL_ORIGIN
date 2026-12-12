"""Parse only strict date requests; never evaluate user-controlled shell code."""
import os, re, json, datetime as dt
from pathlib import Path
from collect import requested_days, progress, JST
def main():
    event=json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())
    title=event['issue']['title']
    m=re.fullmatch(r'\[ORIGIN\] (\d{4}-\d{2}-\d{2}) (\d{4}-\d{2}-\d{2}) [a-f0-9]{8}',title)
    if not m:
        progress(0,'日付の形式が正しくありません。サイトから依頼してください。','rejected')
        raise SystemExit(2)
    try:requested_days(m[1],m[2],dt.datetime.now(JST).date().isoformat())
    except ValueError:
        progress(0,'未来日・逆転・3日を超える期間は受付できません。','rejected');raise SystemExit(2)
    with open(os.environ['GITHUB_OUTPUT'],'a') as out:
        out.write('start='+m[1]+'\nend='+m[2]+'\n')
if __name__=='__main__':main()
