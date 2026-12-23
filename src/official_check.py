"""Compare rebuilt GT drives with the school's official statistics pages (WMT). Usage: DERIVED_DIR"""
import sys,re,html,requests,pandas as pd
from concurrent.futures import ThreadPoolExecutor
D=sys.argv[1]
M={'401856776':6620218,'401856681':6600258,'401858228':6606723,'401858240':6602796,'401858255':6583397,'401858264':6589815,
   '401858273':6620918,'401858281':6620678,'401858287':6620932,'401858297':6600298,'401858310':6618368,'401856760':6620933}
def f(k):
    h=requests.get(f'https://wmt.games/ramblinwreck/stats/match/full/{M[k]}',headers={'User-Agent':'Mozilla/5.0'},timeout=30).text
    ti=html.unescape(re.search('<title>([^<]*)',h).group(1))
    t=re.sub(r'\s+',' ',html.unescape(re.sub(r'<[^>]+>',' ',re.sub(r'<script.*?</script>|<style.*?</style>','',h,flags=re.S))))
    a=ti.split('//')[1].split(' - ')[0].strip(); first='Georgia Tech' in a
    g=lambda pat:(lambda m:(m.group(1) if first else m.group(2)) if m else None)(re.search(pat,t))
    return dict(game=k,title=ti[:70],off_yds=g(r'Total Offense (\d+) Yards (\d+)'),off_plays=g(r'Yards \d+ (\d+) Plays (\d+)'),third=g(r'(\d+ - \d+) 3rd Down Conv\. (\d+ - \d+)'),
      fum=g(r'(\d+ - \d+) Fumbles - Lost (\d+ - \d+)'),cai=g(r'(\d+ - \d+ - \d+) Comp - Att - Int (\d+ - \d+ - \d+)'),fg=g(r'(\d+ - \d+) Field Goals: Made - Total (\d+ - \d+)'),rz=g(r'(\d+ - \d+) Red-Zone: Scores - Chances (\d+ - \d+)'))
with ThreadPoolExecutor(6) as p: o=pd.DataFrame(p.map(f,M))
d=pd.read_parquet(f'{D}/all_drives.parquet'); d=d[(d.season==2026)&(d.off=='59')&(d.excl=='')]
a=d.groupby('game').agg(yards=('yards','sum'),snaps=('n_scrim','sum'),third_s=('third_s','sum'),third_n=('third','sum'),FG=('outcome',lambda s:(s=='FG').sum()),
  FGA=('outcome',lambda s:s.isin(['FG','Missed FG']).sum()),INT=('outcome',lambda s:(s=='INT').sum()),FUM=('outcome',lambda s:(s=='Fumble').sum())).reset_index()
m=o.merge(a); m.to_csv(f'{D}/official_check.csv',index=False); pd.set_option('display.width',300,'display.max_columns',40); print(m.to_string(index=False))
