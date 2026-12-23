"""Rebuild offensive drives from play-by-play. Usage: python build_drives.py RAW_DIR OUT_DIR
Each season runs in its own process. Points credited to a drive are the OFFENSE's points only."""
import sys, re, json
import numpy as np, pandas as pd
from concurrent.futures import ProcessPoolExecutor

SCRIM = {'Rush','Pass Reception','Pass Incompletion','Sack','Rushing Touchdown','Passing Touchdown','Fumble',
         'Fumble Recovery (Own)','Fumble Recovery (Opponent)','Pass Interception Return','Interception',
         'Interception Return Touchdown','Fumble Return Touchdown','Safety','Pass','Pass Completion'}
INTS = {'Pass Interception Return','Interception','Interception Return Touchdown'}
LOST = {'Fumble Recovery (Opponent)','Fumble Return Touchdown'}
KICKOFF = r'^Kickoff'
COLS = ['source_game_id','id','type.text','text','period.number','start.down','start.distance','start.yardsToEndzone','end.yardsToEndzone',
        'statYardage','start.team.id','drive.team.id','drive.id','drive.result','clock.displayValue','homeScore','awayScore',
        'drive.start.text','drive.offensivePlays','drive.yards']
TERMINAL = {'PUNT','TD','FG','DOWNS','MISSED FG','INT','FUMBLE','INT TD','FUMBLE RETURN TD','PUNT TD','FUMBLE TD','SF',
            'BLOCKED FG','PUNT RETURN TD','MISSED FG TD','END OF HALF','END OF GAME','END OF HALF TD','BLOCKED PUNT'}

def secs(s):
    try: m, x = str(s).split(':'); return int(m)*60+int(x)
    except Exception: return np.nan

def build(args):
    raw, y = args
    p = pd.read_parquet(f'{raw}/pbp_{y}.parquet', columns=COLS).reset_index(drop=True)  # skipping logo/JSON columns is much faster
    sch = pd.read_csv(f'{raw}/schedule.csv', dtype={'game':str,'home_id':str,'away_id':str})
    fbs = {re.search(r'teams/(\d+)', i['$ref']).group(1) for i in json.load(open(f'{raw}/fbs_{y}.json'))['items']}
    p = p[p.source_game_id.isin(sch[sch.status=='STATUS_FINAL'].game)].copy()
    p = p.drop_duplicates(['source_game_id','id'])
    p = p.rename(columns={'source_game_id':'game','type.text':'type','period.number':'per','start.down':'down',
        'start.distance':'dist','start.yardsToEndzone':'yte','end.yardsToEndzone':'yte2','statYardage':'yds',
        'start.team.id':'steam','drive.team.id':'dteam','drive.id':'did','drive.result':'dres'})
    p = p.merge(sch[['game','home_id','away_id','date','stype','week','neutral','home_score','away_score','home_name','away_name']], on='game')
    p['type'] = p.type.fillna(''); p['text'] = p.text.fillna('')
    p['clock'] = p['clock.displayValue'].map(secs)
    p['nop'] = p.text.str.contains('NO PLAY', case=False)
    p['kneel'] = p.text.str.contains(r'kneel|takes? a knee|\bknee\b', case=False, regex=True)
    p['spike'] = p.text.str.contains(r'\bspike', case=False, regex=True)
    p['ko'] = p.type.str.contains(KICKOFF)
    # a "Penalty" row whose down counted still has a play inside it: only counted when not NO PLAY and a play is described
    pen_play = p.type.eq('Penalty') & ~p.nop & p.text.str.contains(r'\brush\b|\bpass (?:complete|incomplete)|sacked|\brun for\b', case=False, regex=True)
    p['scrim'] = (p.type.isin(SCRIM) & ~p.nop & p.down.between(1,4)) | (pen_play & p.down.between(1,4))
    p['half'] = np.where(p.per<=2, 1, np.where(p.per<=4, 2, 3))
    # --- possession groups: merge adjacent fragments of one possession (same team+half, first not terminal, no kickoff between)
    dr = p.groupby('did', sort=False).agg(game=('game','first'), team=('dteam','first'), half=('half','first'), res=('dres','first'),
                                          ko=('ko','any'), scr=('scrim','sum')).reset_index()
    prev = dr.shift(1)
    join = (dr.game==prev.game)&(dr.team==prev.team)&(dr.half==prev.half)&~prev.res.isin(TERMINAL)&~dr.ko&(prev.scr>0)&(dr.scr>0)
    dr['poss'] = (~join).cumsum()
    n_merged = int(join.sum())
    p['poss'] = p.did.map(dr.set_index('did').poss)
    # pre-play score = previous row's score in game
    for s in ('home','away'):
        p[f'{s}_pre'] = p.groupby('game')[f'{s}Score'].shift(1).fillna(0)
    # --- penalties against the offense: learn each game's team token from unambiguous fouls
    tok = p.text.str.extract(r'PENALTY\s+([A-Za-z&\-\.]{2,8})\s+([A-Za-z ]+)')
    p['ptok'], foul = tok[0], tok[1].fillna('')
    offf = foul.str.contains('False Start|Delay|Ineligible|Intentional|Illegal Formation|Illegal Shift|Illegal Motion', case=False)
    deff = foul.str.contains('Offside|Encroachment|Pass Interference|Roughing', case=False) & ~foul.str.contains('Offensive', case=False)
    opp = np.where(p.dteam==p.home_id, p.away_id, p.home_id)
    v = pd.DataFrame({'g':p.game,'t':p.ptok,'team':np.where(offf,p.dteam,np.where(deff,opp,None))}).dropna()
    v = v.groupby(['g','t']).team.agg(lambda s:s.value_counts().index[0]).to_dict()
    who = pd.Series([v.get(k) for k in zip(p.game,p.ptok)], index=p.index)
    acc = p.text.str.contains('PENALTY',case=False) & ~p.text.str.contains('declined|offsetting|off-setting',case=False)
    back = (p.yte2 > p.yte) & p.type.eq('Penalty') & p.yte2.between(1,99) & p.yte.between(1,99)
    p['offpen'] = acc & ~p.ko & ~p.type.str.contains('Punt|Field Goal') & np.where(who.notna(), who==p.dteam, back)
    # --- play-level flags
    s = p.scrim
    p['real'] = s & ~p.kneel & ~p.spike
    y_ = p.yds.where(~p.type.isin(INTS), 0).astype(float)
    # fumble rows: the feed's yardage mixes in the recovery, so read the play's own gain from the text where stated
    fum = p.type.isin(LOST|{'Fumble Recovery (Own)','Fumble'})
    tx = p.text[fum]
    e = tx.str.extract(r'loss of (\d+)|for (\d+) y(?:ar)?ds? loss', flags=re.I)
    loss = pd.to_numeric(e[0].fillna(e[1]))
    gain = pd.to_numeric(tx.str.extract(r'for (\d+) y(?:ar)?ds?', flags=re.I)[0])
    y_[fum] = (-loss).fillna(gain).fillna(0).astype(float)
    p['gain'] = y_
    isrush = p.type.isin(['Rush','Rushing Touchdown'])
    ispass = p.type.isin(['Pass Reception','Passing Touchdown','Pass Completion'])
    need = np.where(p.down==1, .5, np.where(p.down==2, .7, 1.))*p.dist
    to = p.type.isin(INTS|LOST)
    p['succ'] = p.real & ~to & ((y_>=need) | p.type.isin(['Rushing Touchdown','Passing Touchdown']))
    p['early'] = p.real & p.down.isin([1,2])
    p['early_s'] = p.early & p.succ
    p['expl'] = p.real & ((isrush&(y_>=10)) | (ispass&(y_>=20)))
    p['expl_alt'] = p.real & ((isrush&(y_>=12)) | (ispass&(y_>=16)))
    p['neg'] = p.real & (p.type.eq('Sack') | (y_<0))
    p['sack'] = p.real & p.type.eq('Sack')
    p['tover'] = s & to
    p['third'] = p.real & (p.down==3)
    p['third_s'] = p.third & p.succ
    p['snap_yte'] = p.yte.where(p.scrim & p.yte.between(1,99))
    p['gain_real'] = np.where(p.real, y_, 0)
    # --- aggregate
    G = p.groupby('poss', sort=False)
    d = G.agg(game=('game','first'), date=('date','first'), stype=('stype','first'), week=('week','first'), neutral=('neutral','first'),
        off=('dteam','first'), home_id=('home_id','first'), away_id=('away_id','first'), home_name=('home_name','first'), away_name=('away_name','first'),
        res=('dres','last'), first_did=('did','first'), start_text=('drive.start.text','first'), feed_plays=('drive.offensivePlays','sum'),
        feed_yards=('drive.yards','last'), n_real=('real','sum'), n_scrim=('scrim','sum'), kneels=('kneel','sum'),
        yards=('gain_real','sum'), reach=('snap_yte','min'), last_yte=('snap_yte','last'), early=('early','sum'), early_s=('early_s','sum'), expl=('expl','sum'), expl_alt=('expl_alt','sum'),
        neg=('neg','sum'), sacks=('sack','sum'), offpen=('offpen','sum'), tover=('tover','sum'), third=('third','sum'), third_s=('third_s','sum'),
        ko=('ko','any'), last_type=('type','last'), end_per=('per','last')).reset_index()
    first = p[(p.scrim | (p.type.eq('Penalty') & ~p.ko)) & p.down.between(1,4)].drop_duplicates('poss').set_index('poss')
    for a,b in dict(start_yte='yte',per='per',clock='clock',hp='home_pre',ap='away_pre',steam='steam',first_text='text').items(): d[a]=d.poss.map(first[b])
    # snap clock printed in the text is the true start; the field is the clock after the play
    t = d.first_text.str.extract(r'^\((\d{1,2}:\d{2})\)')[0].map(secs)
    d['clock'] = t.fillna(d.clock)
    d['is_home'] = d.off==d.home_id
    d['deff'] = np.where(d.is_home, d.away_id, d.home_id)
    d['off_name'] = np.where(d.is_home, d.home_name, d.away_name); d['def_name'] = np.where(d.is_home, d.away_name, d.home_name)
    lastp = p.drop_duplicates('poss', keep='last').set_index('poss')
    d['h_end']=d.poss.map(lastp.homeScore); d['a_end']=d.poss.map(lastp.awayScore)
    own = np.where(d.is_home,d.hp,d.ap); oth=np.where(d.is_home,d.ap,d.hp)
    d['margin']=own-oth
    d['own_delta']=np.where(d.is_home,d.h_end,d.a_end)-own; d['opp_delta']=np.where(d.is_home,d.a_end,d.h_end)-oth
    # the feed's running score can glitch for one play around a try, so prefer the score at the next possession's first snap
    nx = d[d.hp.notna()].groupby('game')[['hp','ap']].shift(-1)
    nown = pd.Series(np.where(d.is_home, nx.hp.reindex(d.index), nx.ap.reindex(d.index)), index=d.index)
    d['own_delta'] = (nown-own).where((nown-own).isin([3,6,7,8]), d.own_delta)
    # following fragments (tries stored separately) may hold the extra point
    ty = p.groupby('poss').type.agg(set)
    offtd = d.poss.map(ty).map(lambda x: bool(x & {'Rushing Touchdown','Passing Touchdown'})).astype(bool)
    r = d.res.fillna('')
    out = np.select([offtd | (r.isin(['TD','FUMBLE TD','END OF HALF TD']) & (d.own_delta>=6)),
        r.eq('FG'), r.isin(['MISSED FG','BLOCKED FG','MISSED FG TD']), r.isin(['INT','INT TD']), r.isin(['FUMBLE','FUMBLE RETURN TD','FUMBLE TD']),
        r.isin(['PUNT','PUNT TD','PUNT RETURN TD']), r.eq('DOWNS'), r.eq('SF')],
        ['TD','FG','Missed FG','INT','Fumble','Punt','Downs','Safety'], '')
    # missing / clock-type result -> infer from the plays, else clock expired
    inf = d.poss.map(ty).map(lambda x: 'FG' if 'Field Goal Good' in x else 'Missed FG' if x&{'Field Goal Missed','Blocked Field Goal'} else
        'Punt' if any(k.startswith('Punt') or k.startswith('Blocked Punt') for k in x) else 'INT' if x&INTS else 'Fumble' if x&LOST else '')
    d['inferred'] = (out=='')&(inf!='')
    d['outcome'] = np.where(out=='', np.where(inf!='', inf, 'Clock'), out)
    d['feed_vs_play_agree'] = (inf=='')|(inf==d.outcome)|(d.outcome.isin(['TD','Safety']))
    d['points'] = np.where(d.outcome.eq('TD'), np.where(d.own_delta.isin([6,7,8]), d.own_delta, 7), np.where(d.outcome.eq('FG'),3,0))
    d['td_points_imputed'] = d.outcome.eq('TD') & ~d.own_delta.isin([6,7,8])
    d['def_score'] = (d.opp_delta>=2)&~d.outcome.isin(['TD','FG'])
    d['prev_out'] = d.groupby('game').outcome.shift(1)
    d['start_type'] = np.where(d.ko,'kickoff', np.where(d.prev_out.isin(['INT','Fumble']),'turnover', np.where(d.prev_out.eq('Punt'),'punt','other')))
    d['season']=y
    d['off_fbs']=d.off.isin(fbs); d['def_fbs']=d.deff.isin(fbs)
    # --- exclusions, in order
    d['excl'] = np.select([d.n_scrim==0, d.n_real==0, d.per>4, d.start_yte.isna()|~d.start_yte.between(1,99), d.clock.isna()|d.per.isna()],
        ['no scrimmage play (kick return, try, fragment)','kneel/spike only','overtime','bad start spot','bad clock'], '')
    d['half_sec']=np.where(d.per.isin([1,3]),900,0)+d.clock
    d['game_sec']=(4-d.per)*900+d.clock
    st = d.start_text.str.extract(r'^\s*(.*?)\s*(\d+)$'); d['txt_num']=pd.to_numeric(st[1])
    d['spot_ok']=(np.minimum(d.start_yte,100-d.start_yte)-np.minimum(d.txt_num,100-d.txt_num)).abs()<=1
    d['team_ok']=d.steam==d.off
    return d.drop(columns=['first_text','hp','ap','h_end','a_end','ko']), dict(season=y, plays=len(p), games=int(p.game.nunique()), merged=n_merged)

if __name__=='__main__':
    raw,out=sys.argv[1:3]
    with ProcessPoolExecutor(5) as ex: R=list(ex.map(build,[(raw,y) for y in range(2022,2027)]))
    d=pd.concat([r[0] for r in R],ignore_index=True); d.to_parquet(f'{out}/all_drives.parquet')
    f=d[d.off_fbs]
    audit=dict(seasons=[r[1] for r in R])
    print(audit); print(pd.crosstab(f.season,f.excl).T)
    k=f[f.excl=='']
    print(k.groupby('season').agg(n=('points','size'),ppd=('points','mean'),score=('points',lambda s:(s>0).mean()),yds=('yards','mean'),spot=('spot_ok','mean'),team=('team_ok','mean'),agree=('feed_vs_play_agree','mean'),imp=('td_points_imputed','mean'),pen=('offpen','mean'),inf=('inferred','sum')).round(3))
    print(pd.crosstab(k.season,k.outcome,normalize='index').round(3))
    g=k[(k.season==2026)&(k.off=='59')]; print(len(g),g.outcome.value_counts().to_dict())
    print(d[(d.season==2026)&(d.off=='59')&(d.excl!='')][['game','first_did','res','excl','n_scrim','start_text']])
