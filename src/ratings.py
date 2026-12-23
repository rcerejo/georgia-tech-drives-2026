"""Opponent strength known BEFORE each game (no leakage). Usage: DERIVED_DIR
Weekly ridge regression of drive points above a field-position curve on offense and defense identities.
Only games from strictly earlier dates enter; last season's final rating (shrunk by half) is the prior. 2022 is burn-in."""
import sys, numpy as np, pandas as pd
D=sys.argv[1]
d=pd.read_parquet(f'{D}/all_drives.parquet'); d=d[(d.excl=='')&(d.off_fbs|d.def_fbs)].copy()
d['day']=(pd.to_datetime(d.date,utc=True)-pd.Timedelta(hours=8)).dt.strftime('%Y-%m-%d')   # US game day
# field-position curve from the burn-in season only
c=np.polyfit(d[d.season==2022].start_yte, d[d.season==2022].points, 3); d['resid']=d.points-np.polyval(c,d.start_yte)
d['o']=np.where(d.off_fbs,d.off,'FCS'); d['f']=np.where(d.def_fbs,d.deff,'FCS')    # FCS teams pooled
d['hfa']=np.where(d.neutral.astype(str)=='True',0,np.where(d.is_home,.5,-.5))
LAM=60.; CARRY=.5
teams=sorted(set(d.o)|set(d.f)); ix={t:i for i,t in enumerate(teams)}; n=len(teams)
def solve(x,prior):
    """x: per game-offense rows (o,f,hfa,sum,cnt); returns coef [off..,def..,hfa,mu]"""
    P=np.full(2*n+2,LAM); P[-2]=200.; P[-1]=200.
    X=np.zeros((len(x),2*n+2)); R=np.arange(len(x))
    if len(x):
        o,f,h,s,k=zip(*x); s=np.array(s,float); k=np.array(k,float)
        X[R,[ix[t] for t in o]]=1; X[R,[n+ix[t] for t in f]]=1; X[:,2*n]=h; X[:,2*n+1]=1
        A=np.diag(P)+X.T@(X*k[:,None]); b=P*prior+X.T@s
    else: A=np.diag(P); b=P*prior
    return np.linalg.solve(A,b)
g=d.groupby(['season','day','game','o','f','hfa']).resid.agg(['sum','size']).reset_index()
prior=np.zeros(2*n+2); out=[]
for y,gs in g.groupby('season'):
    # refresh weekly (ratings frozen Tuesday to Monday)
    wk=pd.to_datetime(gs.day).dt.to_period('W-MON'); 
    for w in sorted(wk.unique()):
        past=gs[wk<w]; co=solve(past[['o','f','hfa','sum','size']].values.tolist(),prior)
        now=gs[wk==w]
        out.append(pd.DataFrame({'game':now.game,'o':now.o,'off_rate':[co[ix[t]] for t in now.o],'def_rate':[co[n+ix[t]] for t in now.f]}))
    co=solve(gs[['o','f','hfa','sum','size']].values.tolist(),prior); prior=co*CARRY; prior[-2:]=co[-2:]
r=pd.concat(out); d=d.merge(r,on=['game','o'],how='left')
d=d[d.off_fbs]; d.to_parquet(f'{D}/drives_rated.parquet')
v=d[d.season>2022]; print('n',len(v),'missing',v.def_rate.isna().sum()); print(v.groupby('season')[['off_rate','def_rate']].std())
print('corr resid~def_rate by season', v.groupby('season').apply(lambda x: np.corrcoef(x.resid,x.def_rate)[0,1]).round(3).to_dict())
x=v[(v.season==2026)&(v.off=='59')].drop_duplicates('game'); print(x[['day','def_name','def_rate','off_rate']])
