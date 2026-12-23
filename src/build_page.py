"""Fill template.html from the analysis outputs. Usage: DERIVED_DIR"""
import sys,json,re,shutil,pandas as pd
D=sys.argv[1]; J=lambda f:json.load(open(f'{D}/{f}.json')); G,E,M,T=J('gt'),J('explain'),J('models'),J('third')
d=pd.read_csv(f'{D}/gt_drives_2026.csv',dtype={'game':str}); o=G['overall']
S={'Colorado':'COLO','Tennessee':'TENN','Mercer':'MER','Stanford':'STAN','Duke':'DUKE','Virginia Tech':'VT','Boston College':'BC','Pittsburgh':'PITT','Louisville':'LOU','Clemson':'CLEM','Wake Forest':'WAKE','Georgia':'UGA'}
def nm(x): return max((k for k in S if x.startswith(k)),key=len)
day=lambda s:(pd.Timestamp(s)-pd.Timedelta(hours=8)).strftime('%b %d').replace(' 0',' ')
gi={}; games=[]
for i,g in enumerate(G['games']):
    x=d[d.game==g['game']]; gi[g['game']]=i; n=nm(g['opp'])
    games.append(dict(opp=n,short=S[n],day=day(g['date']),loc=g['loc'],n=g['n'],act=int(g['act']),xp=round(g['xp'],2),oe=round(g['oe'],2),ci=[round(v,1) for v in g['ci']],esr=round(x.early_s.sum()/x.early.sum(),4),xr=round(x.expl.sum()/x.n_real.sum(),4)))
def dr(r): return dict(g=gi[r.game],q=int(r.per),ck=f'{int(r.clock)//60}:{int(r.clock)%60:02d}',st=int(r.start_yte),re=int(min(r.reach,r.start_yte)),n=int(r.n_real),y=int(r.yards),out=r.outcome,pts=int(r.points),xp=round(r.xp,2),e=f'{int(r.early_s)} of {int(r.early)}',x=int(r.expl),neg=int(r.neg))
drives=[dr(r) for r in d.itertuples()]
def case(opp,q,st,t,p):
    m=[x for x in drives if games[x['g']]['opp']==opp and x['q']==q and x['st']==st]; assert m,opp  # first match in game order
    return dict(d=m[0],t=t,p=p)
cases=[case('Virginia Tech',1,75,'75 yards, no points','Five of seven early downs succeeded and two plays were explosive. The drive ended with a fumble at the goal line that went out for a touchback. Yards alone would call it a success.'),
 case('Clemson',3,81,'Three plays, 81 yards, touchdown','A 19-yard run, a 9-yard run and a 53-yard touchdown run. It never faced a third down.'),
 case('Pittsburgh',4,68,'A 14-play drive that ended at the 3','It converted a fourth-and-14 and reached first-and-goal at the 3, trailing by 23. Four straight incompletions followed.'),
 case('Louisville',4,98,'98 yards when little was expected','From its own 2, the offense overcame two sacks and a failed third down, then scored on fourth-and-4. It trailed by 27, when defenses often play differently.')]
b={x['name']:x for x in G['bench']}; m=[x for x in E['models'] if x['sample']=='All drives' and not x['model'].startswith('DIFF')]; m={x['model']:x for x in m}
H=[('Pre-drive situation','Pre-drive situation',0),('Early-down success, explosives, drive-killers alone','Three factors alone',1),('Total yards alone','Total yards alone',0),('Situation + the three factors','Situation + three factors',1),('Situation + total yards','Situation + total yards',0),('Everything','Situation + yards + three factors',0)]
A={'esr':'Early-down success, 40% to 60%','any_expl':'At least one explosive play','any_neg':'At least one sack or lost-yardage play','any_pen':'At least one offensive penalty'}
data=dict(key=dict(early=b['Early-down success rate'],expl=b['Explosive plays per play'],third=b['Third-down conversion rate']),games=games,drives=drives,third=T,fg=dict(esr=G['fbs_games']['esr'],xr=G['fbs_games']['xr']),
 hyp=[dict(n=n,v=m[k]['ll'],b=m[k]['brier'],c=c) for k,n,c in H],ame=[dict(n=A[a['name']],v=a['est'],ci=a['ci']) for a in E['ame']],cal=M['calibration'],
 fp=[dict(k=k.replace('Opp.','Opponent’s'),**{q:G['fp'][k][q] for q in('n','act','xp','oe','ci')}) for k in ['Own 1-20','Own 21-25','Own 26-34','Own 35-49','Opp. territory']],bench=G['bench'],
 models=[dict(n=x['index'],ll=x['log_loss'],br=x['brier'],mae=x['mae']) for x in M['test']],cases=cases)
z={x['zone'][:6]:x for x in G['zones']}; own,mid,rz=z['Own te'],z['Opp. 2'],z['Red zo']; c=G['competitive']; p=lambda v,k=0:f'{v*100:.{k}f}%'; s=lambda v,k=2:('−' if v<0 else '+')+f'{abs(v):.{k}f}'
ex=d.assign(s=d.points>0).groupby(d.expl>0).s.mean()
V=dict(t_conv=T['conv'],t_n=T['n'],t_rank=T['rank'][0],t_teams=T['rank'][1],n=o['n'],act=int(d.points.sum()),xp=f'{d.xp.sum():.0f}',oe=s(o['oe']),lo=s(o['ci'][0]),hi=s(o['ci'][1]),ppd=f"{o['act']:.2f}",xpd=f"{o['xp']:.2f}",score=p(o['score']),pscore=p(o['p']),rank=G['rank'][0],teams=G['rank'][1],
 own=own['n'],ownf=p(own['fbs_share']),mid=p(mid['score']),midf=p(mid['fbs_score']),midn=mid['n'],rz=p(rz['td']),rzf=p(rz['fbs_td']),rzn=rz['n'],td=f"{T['dist'][0]:.1f}",tdf=f"{T['dist'][1]:.1f}",texp=p(T['exp'],1),trate=p(T['rate'],1),tgap=f"{abs(T['rate']-T['exp'])*100:.1f}",tlo=f"{-T['diff_ci'][1]*100:.1f}",thi=f"{-T['diff_ci'][0]*100:.1f}",
 hn=f"{M['n_test']:,}",exs=p(ex[True]),exn=p(ex[False]),an=f"{E['n']:,}",tor=p(E['to_rate'],1),gain=f"{M['gain'][0]:.3f}",glo=f"{M['gain'][1]:.3f}",ghi=f"{M['gain'][2]:.3f}",mae=f"{next(x['mae'] for x in M['test'] if x['index']==M['chosen_points']):.1f}",tn=f"{M['n_test']:,}",coe=s(c['oe']),clo=s(c['ci'][0]),chi=s(c['ci'][1]),bias=f"{M['bias']:.2f}")
h=open('src/template.html',encoding='utf8').read(); used=set(re.findall(r'\{\{(\w+)\}\}',h)); assert used==set(V),used^set(V)
for k,v in V.items(): h=h.replace('{{'+k+'}}',str(v))
h=h.replace('/*DATA*/',json.dumps(data,ensure_ascii=False,separators=(',',':'))); open('site/index.html','w',encoding='utf8').write(h)
d.drop(columns=['poss']).round(4).to_csv('data/derived/gt_drives_2026.csv',index=False)
for f in('gt','explain','models','third'): shutil.copy(f'{D}/{f}.json','data/derived/')
shutil.copy(f'{D}/official_check.csv','data/derived/'); print(len(h),json.dumps(V,ensure_ascii=True))
