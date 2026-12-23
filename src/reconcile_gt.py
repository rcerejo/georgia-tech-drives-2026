"""Check rebuilt GT drives against final scores and the box score. Usage: RAW DERIVED"""
import sys,json,pandas as pd
pd.set_option('display.width',250,'display.max_columns',40)
raw,out=sys.argv[1:3]
d=pd.read_parquet(f'{out}/all_drives.parquet'); g=d[(d.season==2026)&(d.off=='59')]; k=g[g.excl=='']
sch=pd.read_csv(f'{raw}/schedule.csv',dtype={'game':str,'home_id':str,'away_id':str}); rows=[]
for gid,x in k.groupby('game',sort=False):
    s=sch[sch.game==gid].iloc[0]; fin=s.home_score if s.home_id=='59' else s.away_score
    j=json.load(open(f'{raw}/sum_{gid}.json',encoding='utf8'))
    b=[t for t in j['boxscore']['teams'] if t['team']['id']=='59'][0]; b={q['name']:q['displayValue'] for q in b['statistics']}
    sp=[q for q in j['scoringPlays'] if q['team']['id']=='59']
    rows.append(dict(game=gid,date=s.date[:10],drives=len(x),drive_pts=x.points.sum(),final=fin,gap=fin-x.points.sum(),TD=(x.outcome=='TD').sum(),FG=(x.outcome=='FG').sum(),
       scoring=' '.join(q['type'].get('abbreviation') or q['type']['text'] for q in sp),yds=x.yards.sum(),box_yds=b.get('totalYards'),box_pen=b.get('totalPenaltiesYards'),pen=x.offpen.sum(),to=x.tover.sum(),box_to=b.get('turnovers'),plays=x.n_scrim.sum(),box_3rd=b.get('thirdDownEff'),third=f'{x.third_s.sum()}-{x.third.sum()}'))
print(pd.DataFrame(rows).sort_values('date').to_string(index=False))
print(k[~k.spot_ok|~k.team_ok|k.inferred|k.td_points_imputed|~k.feed_vs_play_agree|k.def_score][['game','first_did','start_text','start_yte','res','outcome','points','own_delta','opp_delta','inferred','spot_ok']].to_string())
