import requests,json,pandas as pd
from concurrent.futures import ThreadPoolExecutor
U="https://site.api.espn.com/apis/site/v2/sports/football/college-football/scoreboard"
def f(a):
    y,t,w=a
    for k in range(3):
        try:
            r=requests.get(U,params=dict(dates=y,seasontype=t,week=w,groups=80,limit=400),timeout=30); r.raise_for_status(); break
        except Exception as e: err=e
    else: print('FAIL',a,err); return []
    o=[]
    for e in r.json().get('events',[]):
        c=e['competitions'][0]; T={x['homeAway']:x for x in c['competitors']}
        o.append(dict(game=e['id'],season=y,stype=t,week=w,date=e['date'],status=c['status']['type']['name'],neutral=c.get('neutralSite'),periods=c['status'].get('period'),
          **{f'{s}_{k}':v for s in('home','away') for k,v in dict(id=T[s]['team']['id'],name=T[s]['team'].get('displayName'),abbr=T[s]['team'].get('abbreviation'),conf=T[s]['team'].get('conferenceId'),score=int(T[s].get('score') or 0)).items()}))
    return o
jobs=[(y,2,w) for y in range(2022,2027) for w in range(1,17)]+[(y,3,w) for y in range(2022,2027) for w in (1,999)]
with ThreadPoolExecutor(6) as p: R=[x for l in p.map(f,jobs) for x in l]
d=pd.DataFrame(R).drop_duplicates('game'); d.to_csv('data/raw/schedule.csv',index=False); print(d.groupby(['season','stype']).size(), d.status.value_counts())
