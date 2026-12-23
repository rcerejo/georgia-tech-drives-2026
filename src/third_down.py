"""Is GT's third-down gap explained by distance or defense? Usage: RAW DERIVED"""
import sys,json,numpy as np,pandas as pd
from sklearn.linear_model import LogisticRegression
raw,D=sys.argv[1:3]; rng=np.random.default_rng(3)
t=pd.read_parquet(f'{D}/pred_2026.parquet',columns=['game','off','def_rate'] ).drop_duplicates(['game','off'])
p=pd.read_parquet(f'{raw}/pbp_2026.parquet',columns=['source_game_id','drive.team.id','type.text','text','start.down','start.distance','start.yardsToEndzone','statYardage','period.number'])
p.columns=['game','off','type','text','dn','dist','yte','yds','per']
T={'Rush','Pass Reception','Pass Incompletion','Sack','Rushing Touchdown','Passing Touchdown','Fumble Recovery (Own)','Fumble Recovery (Opponent)','Pass Interception Return','Interception','Interception Return Touchdown','Fumble Return Touchdown'}
p=p[p.type.isin(T)&~p.text.str.contains('NO PLAY|kneel|spike',case=False)&(p.per<=4)&(p.dist>0)].merge(t,on=['game','off'])
x=p[p.dn==3].copy()
x['conv']=((x.yds>=x.dist)&~x.type.isin(['Fumble Recovery (Opponent)','Pass Interception Return','Interception','Interception Return Touchdown','Fumble Return Touchdown'])|x.type.isin(['Rushing Touchdown','Passing Touchdown'])).astype(int)
F=lambda z:np.column_stack([np.log(z.dist),z.dist.clip(upper=25)/10,(z.dist<=1),z.def_rate,(z.yte<=z.dist+.5),z.yte/100])
f,g=x[x.off!='59'],x[x.off=='59'].copy()
g['e']=LogisticRegression(C=10,max_iter=1000).fit(F(f),f.conv).predict_proba(F(g))[:,1]
def bt(a): 
    q=a.groupby('game').apply(lambda z:pd.Series([(z.conv-z.e).sum(),len(z)])).values; i=rng.integers(0,len(q),(5000,len(q))); return [float(v) for v in np.percentile(q[i,0].sum(1)/q[i,1].sum(1),[2.5,97.5])]
b=lambda z:pd.cut(z.dist,[0,3,6,9,99],labels=['1-3','4-6','7-9','10+']).astype(str)
R=dict(n=len(g),conv=int(g.conv.sum()),rate=float(g.conv.mean()),exp=float(g.e.mean()),diff_ci=bt(g),fbs=float(f.conv.mean()),dist=[float(g.dist.mean()),float(f.dist.mean())],
 buckets=[dict(b=k,n=int((b(g)==k).sum()),conv=int(g[b(g)==k].conv.sum()),gt=float(g[b(g)==k].conv.mean()),exp=float(g[b(g)==k].e.mean()),fbs=float(f[b(f)==k].conv.mean()),gt_share=float((b(g)==k).mean()),fbs_share=float((b(f)==k).mean())) for k in ['1-3','4-6','7-9','10+']])
tm=x.groupby('off').conv.agg(['mean','size']); tm=tm[tm['size']>=60]['mean']; R['rank']=[int(tm.rank(ascending=False)['59']),len(tm)]
json.dump(R,open(f'{D}/third.json','w'),indent=1); print(json.dumps(R,indent=0))
