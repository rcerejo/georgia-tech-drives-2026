"""GT vs expectation (part 'gt') and within-drive explanation (part 'explain'). Usage: DERIVED_DIR PART"""
import sys,json,warnings,numpy as np,pandas as pd
warnings.filterwarnings('ignore')
D,part=sys.argv[1:3]; rng=np.random.default_rng(7); GT='59'
def ci(x): return [float(v) for v in np.percentile(x,[2.5,97.5])]
def feats(d):
    d=d.copy(); d['score']=(d.points>0).astype(int); d['esr']=np.where(d.early>0,d.early_s/d.early.clip(lower=1),0)
    d['any_expl']=(d.expl>0).astype(int); d['any_neg']=(d.neg>0).astype(int); d['any_pen']=(d.offpen>0).astype(int); d['any_to']=(d.tover>0).astype(int)
    d['threeout']=((d.n_real<=3)&(d.outcome=='Punt')).astype(int)
    d['fp']=pd.cut(d.start_yte,[0,50,65,74,79,99],labels=['Opp. territory','Own 35-49','Own 26-34','Own 21-25','Own 1-20']).astype(str)
    return d
if part=='gt':
    t=feats(pd.read_parquet(f'{D}/pred_2026.parquet')); t['oe']=t.points-t.xp
    g=t[t.off==GT].sort_values(['date','poss']).copy(); f=t[t.off!=GT]
    def boot(x,col='oe',B=5000):
        q=x.groupby('game')[col].agg(['sum','size']).values
        i=rng.integers(0,len(q),(B,len(q))); return ci(q[i,0].sum(1)/q[i,1].sum(1))
    def summ(x): return dict(n=len(x),games=int(x.game.nunique()),act=float(x.points.mean()),xp=float(x.xp.mean()),oe=float(x.oe.mean()),ci=boot(x),tot=float(x.oe.sum()),score=float(x.score.mean()),p=float(x.p_score.mean()))
    R=dict(overall=summ(g),no_uga=summ(g[g.deff!='61']),no_fcs=summ(g[g.def_fbs]),fbs_bias=float(f.oe.mean()))
    comp=g[(g.margin.abs()<=21)|(g.per<=2)]; R['competitive']=summ(comp)
    tm=t[t.groupby('off').off.transform('size')>=60].groupby(['off','off_name']).agg(oe=('oe','mean'),n=('oe','size'),raw=('points','mean')).reset_index()
    tm['rank']=tm.oe.rank(ascending=False); R['rank']=[int(tm[tm.off==GT]['rank'].iloc[0]),len(tm),int(tm.raw.rank(ascending=False)[tm.off==GT].iloc[0])]; R['team_oe']=[round(float(v),3) for v in tm.oe]
    R['fp']={k:summ(x) for k,x in g.groupby('fp')}
    R['fp_fbs']={k:float(x.oe.mean()) for k,x in f.groupby('fp')}
    R['half']={int(k):summ(x) for k,x in g.groupby(g.per.gt(2).astype(int)+1)}
    ga=[]
    for k,x in g.groupby('game',sort=False):
        o=x.oe.values; b=o[rng.integers(0,len(o),(5000,len(o)))].sum(1)
        ga.append(dict(game=k,date=x.date.iloc[0],opp=x.def_name.iloc[0],loc='N' if str(x.neutral.iloc[0])=='True' else 'vs' if x.is_home.iloc[0] else 'at',n=len(x),act=float(x.points.sum()),xp=float(x.xp.sum()),oe=float(o.sum()),ci=ci(b),def_rate=float(x.def_rate.iloc[0])))
    R['games']=ga
    # benchmark: FBS drives reweighted to GT's mix of start zone x opposing-defense third
    cut=np.quantile(f.def_rate,[1/3,2/3]); 
    for x in (g,f): x['cell']=x.fp+'|'+np.digitize(x.def_rate,cut).astype(str)
    w=g.cell.value_counts(normalize=True); f['w']=f.cell.map(w).fillna(0)/f.cell.map(f.cell.value_counts())
    M=dict(points='Points per drive',score='Drives that scored',esr='x',threeout='Three-and-outs',any_expl='Drives with an explosive play',any_neg='Drives with a negative play',any_pen='Drives with an offensive penalty',any_to='Drives with a turnover')
    B=[]
    def rate(x,num,den,w=None):
        w=1 if w is None else w; return float((x[num]*w).sum()/(x[den]*w).sum())
    t1=[('Early-down success rate','early_s','early'),('Third-down conversion rate','third_s','third'),('Explosive plays per play','expl','n_real'),('Negative plays per play','neg','n_real')]
    for x in (g,f): x['one']=1
    t1+=[(v,k,'one') for k,v in M.items() if v!='x']
    for name,a,b in t1:
        q=g.groupby('game')[[a,b]].sum().values.astype(float); i=rng.integers(0,len(q),(5000,len(q)))
        B.append(dict(name=name,gt=rate(g,a,b),ci=ci(q[i,0].sum(1)/q[i,1].sum(1)),fbs=rate(f,a,b,f.w)))
    R['bench']=B
    # where drives that did not score ended: deepest snap
    def zone(x): return pd.cut(x.reach,[0,20,40,60,99],labels=['Red zone (inside opp. 20)','Opp. 21-40','Midfield (40 to 40)','Own territory (short of own 40)']).astype(str)
    g['zone']=zone(g); f['zone']=zone(f); Z=[]
    for z in ['Red zone (inside opp. 20)','Opp. 21-40','Midfield (40 to 40)','Own territory (short of own 40)']:
        a,b=g[g.zone==z],f[f.zone==z]
        Z.append(dict(zone=z,n=len(a),share=len(a)/len(g),fbs_share=float(b.w.sum()),score=float(a.score.mean()),fbs_score=float((b.score*b.w).sum()/b.w.sum()),ppd=float(a.points.mean()),fbs_ppd=float((b.points*b.w).sum()/b.w.sum()),td=float((a.outcome=='TD').mean()),fbs_td=float(((b.outcome=='TD')*b.w).sum()/b.w.sum()),ends=a[a.score==0].outcome.value_counts().to_dict()))
    R['zones']=Z
    R['outcomes']={k:[int((g.outcome==k).sum()),float((g.outcome==k).mean()),float(((f.outcome==k)*f.w).sum())] for k in ['TD','FG','Punt','Downs','INT','Fumble','Missed FG','Clock','Safety']}
    R['split']={n:{c:float(x[c].mean()) for c in ['esr','any_expl','any_neg','any_pen','any_to','yards','n_real','start_yte']}|dict(n=len(x)) for n,x in [('scored',g[g.score==1]),('empty',g[g.score==0])]}
    c=['game','date','def_name','is_home','poss','per','clock','start_yte','margin','start_type','n_real','yards','outcome','points','xp','p_score','early','early_s','expl','neg','offpen','tover','third','third_s','reach','def_score','def_rate']
    g[c].to_csv(f'{D}/gt_drives_2026.csv',index=False)
    # distribution of game-level early success/explosive for FBS offenses (>=6 drives)
    h=t[t.off!=GT].groupby(['game','off']).agg(es=('early_s','sum'),e=('early','sum'),x=('expl','sum'),p=('n_real','sum'),n=('score','size'),pt=('points','mean')).query('n>=6')
    R['fbs_games']=dict(esr=[round(v,3) for v in np.percentile(h.es/h.e,[10,25,50,75,90])],xr=[round(v,3) for v in np.percentile(h.x/h.p,[10,25,50,75,90])])
    json.dump(R,open(f'{D}/gt.json','w'),indent=1)
    for k in ('overall','competitive','no_uga','no_fcs','half','fp','rank','fbs_bias','split','outcomes','fbs_games'): print(k,json.dumps(R[k],default=lambda v:v)[:900])
    print(pd.DataFrame(ga).round(2).drop(columns=['game']).to_string()); print(pd.DataFrame(B).round(3).to_string()); print(pd.DataFrame(Z).round(3).to_string())
else:
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler,SplineTransformer
    from sklearn.pipeline import make_pipeline
    from sklearn.compose import make_column_transformer
    from sklearn.metrics import log_loss,brier_score_loss
    d=feats(pd.read_parquet(f'{D}/drives_rated.parquet')); d=d[(d.season>=2023)&(d.n_real>0)]; d['late']=d.half_sec.clip(0,240)
    tr,te=d[d.season<=2025],d[d.season==2026]; nt=(te.off!=GT).values
    base=['start_yte','late']; lin0=['def_rate']; comp=['esr','any_expl','any_neg','any_pen','any_to']; core=['esr','any_expl','any_neg','any_pen']
    def mk(sp,ln): 
        return make_pipeline(make_column_transformer((make_pipeline(SplineTransformer(n_knots=5),StandardScaler()),sp),(StandardScaler(),ln)),LogisticRegression(C=1.,max_iter=600))
    S={'Pre-drive situation':(base,lin0),'Total yards alone':(['yards'],[]),'Early-down success, explosives, drive-killers alone':(['esr'],comp[1:]),
       'Situation + total yards':(base+['yards'],lin0),'Situation + the three factors':(base+['esr'],lin0+comp[1:]),'Situation + factors, no turnovers':(base+['esr'],lin0+core[1:]),
       'Everything':(base+['yards','esr'],lin0+comp[1:])}
    out=[]; 
    for sub in ('All drives','Drives without a turnover'):
        a=tr if sub=='All drives' else tr[tr.any_to==0]; b=te if sub=='All drives' else te[te.any_to==0]; n=(b.off!=GT).values
        ls={}
        for k,(s,l) in S.items():
            if sub!='All drives': l=[c for c in l if c!='any_to']
            if sub!='All drives' and k=='Situation + factors, no turnovers': continue
            p=mk(s,l).fit(a,a.score).predict_proba(b)[:,1]; ls[k]=np.clip(p,1e-4,1-1e-4)
            out.append(dict(sample=sub,model=k,ll=log_loss(b.score[n],ls[k][n]),brier=brier_score_loss(b.score[n],p[n]),gt_ll=log_loss(b.score[~n],ls[k][~n])))
        L=lambda p:-(b.score*np.log(p)+(1-b.score)*np.log(1-p))
        for x1,x2 in (('Total yards alone','Early-down success, explosives, drive-killers alone'),('Situation + total yards','Situation + the three factors')):
            q=(L(ls[x2])-L(ls[x1]))[n].groupby(b.game[n]).agg(['sum','size']).values; i=rng.integers(0,len(q),(2000,len(q)))
            print(sub,'|',x2,'minus',x1,round(q[:,0].sum()/q[:,1].sum(),4),ci(q[i,0].sum(1)/q[i,1].sum(1)))
            out.append(dict(sample=sub,model=f'DIFF {x2} minus {x1}',ll=float(q[:,0].sum()/q[:,1].sum()),ci=ci(q[i,0].sum(1)/q[i,1].sum(1))))
    # adjusted associations on 2026 FBS drives without a turnover: change in scoring probability, game bootstrap
    b=te[nt&(te.any_to==0).values].reset_index(drop=True); sp=SplineTransformer(n_knots=5).fit(b[base])
    X=np.hstack([StandardScaler().fit_transform(sp.transform(b[base])),b[lin0].values,b[core].values]); y=b.score.values; k0=X.shape[1]-len(core)
    gi=[v for v in b.groupby('game').indices.values()]
    def ame(ix):
        m=LogisticRegression(C=10.,max_iter=300).fit(X[ix],y[ix]); o=[]
        for j in range(len(core)):
            A,Z=X[ix].copy(),X[ix].copy()
            if core[j]=='esr': A[:,k0+j]=.6; Z[:,k0+j]=.4
            else: A[:,k0+j]=1; Z[:,k0+j]=0
            o.append((m.predict_proba(A)[:,1]-m.predict_proba(Z)[:,1]).mean())
        return o
    pt=ame(np.arange(len(b))); bs=np.array([ame(np.concatenate([gi[i] for i in rng.integers(0,len(gi),len(gi))])) for _ in range(150)])
    am=[dict(name=n,est=float(p),ci=ci(bs[:,j])) for j,(n,p) in enumerate(zip(core,pt))]
    to=te[nt&(te.any_to==1).values]; print(am,'score rate with turnover',to.score.mean(),len(to))
    raw={c:[float(te[nt&(te[c]==1).values].score.mean()),float(te[nt&(te[c]==0).values].score.mean())] for c in ['any_expl','any_neg','any_pen','any_to']}
    json.dump(dict(models=out,ame=am,raw=raw,n=len(b),to_rate=float(to.score.mean())),open(f'{D}/explain.json','w'),indent=1)
    print(pd.DataFrame(out)[['sample','model','ll','brier','gt_ll']].round(4).to_string()); print(raw)
