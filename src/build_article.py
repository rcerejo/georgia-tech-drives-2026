"""Portfolio version of the study, in the site's own article format. Usage: python build_article.py STUDY_DIR SITE_REPO"""
import sys,re,json,shutil
A,R=sys.argv[1:3]
src=open(f'{A}/site/index.html',encoding='utf8').read()
js=re.search(r'<script>(\{\nconst D=.*?\})</script></body>',src,re.S).group(1)
D=json.loads(re.search(r'const D=(\{.*?\});\nconst \$',js,re.S).group(1))
def sub(a,b,n=1):
    global js; assert js.count(a)>=1,a; js=js.replace(a,b)
for a,b in (('var(--ink)','var(--text)'),('var(--mut)','var(--muted)'),('light-dark(#fff,#222)','var(--panel)')): sub(a,b)
sub('Object.keys(draws).forEach','Object.keys(draws).filter($).forEach')
sub("const tb=(i,h,r)=>$(i).innerHTML=","const tb=(i,h,r)=>{if($(i))$(i).innerHTML=")
sub("</tr>`).join('')}</tbody>`;\ntb('fp'","</tr>`).join('')}</tbody>`};\ntb('fp'")
b={x['name']:x for x in D['bench']}; p=lambda v,k=0:f'{v*100:.{k}f}%'
G=json.load(open(f'{A}/data/derived/gt.json')); Z={x['zone'][:6]:x for x in G['zones']}; o=G['overall']; T=D['third']
mid,rz,own=Z['Opp. 2'],Z['Red zo'],Z['Own te']; to,f3=b['Third-down conversion rate'],b['Three-and-outs']; fu=G['outcomes']['Fumble']
rows=[('Third down','Third downs converted',p(to['gt'],1),p(to['fbs'],1),f"{T['n']} attempts"),
 ("Opponent’s 40 to 21",'Drives that got no closer and still scored',p(mid['score']),p(mid['fbs_score']),f"{mid['n']} drives"),
 ('Red zone','Trips ending in a touchdown',p(rz['td']),p(rz['fbs_td']),f"{rz['n']} drives"),
 ('Three-and-outs','Share of drives',p(f3['gt']),p(f3['fbs']),'136 drives'),('Lost fumbles','Share of drives',p(fu[1],1),p(fu[2],1),f'{fu[0]} fumbles')]
tab=''.join('<tr>'+''.join(f'<td>{c}</td>' for c in r)+'</tr>' for r in rows)
U='https://rcerejo.github.io/'; desc='Third down, the opponent’s 40 to 21, and the red zone: where Georgia Tech’s 2026 offense fell behind comparable FBS drives.'
fig=lambda i,h,c,k='',w='':f'<figure class="research-figure"><h3>{h}</h3>{k}<div class="chart-scroll"><svg id="{i}" role="img" aria-label="{h}"{w}></svg></div><p class="figure-caption">{c}</p></figure>'
key=lambda *x:'<div class="key">'+''.join(f'<span><i style="background:var({c})"></i>{n}</span>' for c,n in x)+'</div>'
H=f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Where Georgia Tech’s 2026 offensive drives broke down — an analysis by Roshan Cerejo.">
<title>Where Georgia Tech’s Drives Broke Down — Roshan Cerejo</title>
<meta property="og:type" content="article"><meta property="og:title" content="Where Georgia Tech’s 2026 drives broke down"><meta property="og:description" content="{desc}"><meta property="og:url" content="{U}georgia-tech-drives-2026.html"><meta property="og:image" content="{U}assets/georgia-tech-drives-2026.png"><meta name="twitter:card" content="summary_large_image">
<link rel="stylesheet" href="styles.css?v=7">
<style>body{{--gt:#d9c67c;--fbs:#8f959c;--s1:#338ced;--s2:#e76624;--s3:#00a888}}body.light{{--gt:#003057;--fbs:#8a939d;--s1:#257de0;--s2:#f47230;--s3:#00b894}}
.research-figure{{margin:38px 0;border-top:1px solid var(--line);padding-top:18px}}.research-figure h3{{margin:0 0 12px;color:var(--text)}}.research-figure svg{{display:block;width:100%;overflow:visible}}.research-figure svg text{{font-family:inherit;font-size:12px;fill:var(--muted)}}.research-figure svg .b{{fill:var(--text);font-weight:600}}
.chart-scroll{{overflow-x:auto}}.figure-caption{{font-size:.75rem!important}}.key{{display:flex;flex-wrap:wrap;gap:6px 18px;font-size:.75rem;color:var(--muted);margin-bottom:12px}}.key i{{display:inline-block;width:10px;height:10px;margin-right:7px}}
.cases{{display:grid;grid-template-columns:1fr 1fr;gap:28px}}.cases .note{{font-size:.75rem;color:var(--muted)}}.track{{height:24px;margin:10px 0;position:relative;background:var(--panel);border:1px solid var(--line)}}.track i{{position:absolute;top:7px;height:8px}}.track u{{position:absolute;top:0;bottom:0;width:1px;background:var(--line)}}
details summary{{cursor:pointer;color:var(--accent);padding:12px 0}}.long{{max-height:460px;overflow:auto}}
#tip{{position:fixed;z-index:9;pointer-events:none;background:var(--text);color:var(--bg);font-size:12px;line-height:1.5;padding:8px 11px;max-width:290px;white-space:pre-line;display:none}}@media(max-width:700px){{.cases{{grid-template-columns:1fr}}}}</style>
</head>
<body>
<header class="site-header shell"><a class="brand" href="index.html">roshan</a><nav aria-label="Primary navigation"><a href="index.html#about">about</a><a href="index.html#experience">experience</a><a href="index.html#projects">projects</a><a href="index.html#analysis">analysis</a><a href="https://github.com/rcerejo" target="_blank" rel="noreferrer">github ↗</a></nav><button class="theme-toggle" type="button" aria-label="Toggle color theme">◐</button></header>
<main class="shell case-study"><a class="back-analysis" href="index.html#analysis">← back to analysis</a>
<p class="case-kicker">analysis article</p><h1>Where Georgia Tech’s Drives Broke Down</h1><p class="case-subtitle">A drive-by-drive study of the 2026 football season</p><div class="case-meta"><span>predictive modeling</span><span>sports analytics</span><span>python</span></div>
<p>Georgia Tech finished 3–9. This analysis rebuilds every offensive drive of the season and compares each one with what an average FBS offense would be expected to do from the same spot against the same defense.</p>
<div class="metric-grid"><div class="metric"><strong>136</strong><span>Georgia Tech drives</span></div><div class="metric"><strong>93</strong><span>ended without points</span></div><div class="metric"><strong>{p(to['gt'],1)}</strong><span>of third downs converted</span></div><div class="metric"><strong>78K</strong><span>FBS drives, 2023–26, for comparison</span></div></div>
<h2>Research question</h2>
<p>Where did Georgia Tech’s offensive drives break down in 2026, and what separated scoring drives from stalled ones after accounting for field position and opponent strength?</p>
<p>The starting hypothesis was that early-down efficiency, explosive plays and drive-killing events would explain scoring better than total yards.</p>
<h2>Where drives broke down</h2>
<div class="finding"><p><strong>The offense moved the ball normally on early downs, then failed to extend drives on third down.</strong></p><p>Early-down success was {p(b['Early-down success rate']['gt'],1)}, against {p(b['Early-down success rate']['fbs'],1)} for comparable drives. Third-down conversion ranked {T['rank'][0]}th of {T['rank'][1]} FBS offenses.</p></div>
<table class="data-table"><thead><tr><th>Where</th><th>Measure</th><th>Georgia Tech</th><th>Comparable FBS</th><th>Sample</th></tr></thead><tbody>{tab}</tbody></table>
<p>Leaving their own end was not the problem. {own['n']} drives ({p(own['share'])}) never got past Georgia Tech’s own 40, the same share as the benchmark. The gap opened once drives crossed midfield. Third down is the best-supported finding; the other rows rest on small counts.</p>
{fig('field','Every drive, from first snap to deepest snap','Grouped by points scored; Georgia Tech moves left to right. Hover or tap a line for the drive.',key(('--s1','scored'),('--s3','punt'),('--s2','turnover or failed fourth down'),('--fbs','missed kick or clock ran out')))}
<h2>Third down was not a distance problem</h2>
<p>Georgia Tech’s average third down was {T['dist'][0]:.1f} yards, the same as the rest of FBS. After adjusting for distance, field position and defense, {p(T['exp'],1)} conversions would be typical. The gap was {abs(T['rate']-T['exp'])*100:.1f} percentage points (95% interval {-T['diff_ci'][1]*100:.1f} to {-T['diff_ci'][0]*100:.1f}), and it appeared at every distance.</p>
{fig('third','Third-down conversion by yards to go','Third down was one of about a dozen measures examined, and it was singled out after seeing the results. Treat it as a strong lead, not proof.',key(('--gt','Georgia Tech'),('--fbs','expected')))}
{fig('early','Early downs and explosive plays, game by game','Shaded band: the middle half of FBS single-game results in 2026. Success means gaining half the needed yards on first down or 70% on second. Explosive means a 10+ yard run or 20+ yard completion.')}
<h2>Data and drive reconstruction</h2>
<p>Drives were rebuilt from ESPN play-by-play for 2022–26, archived by SportsDataverse. Kick-return touchdowns, stray extra-point records, overtime and kneel-only possessions are excluded. Only the offense’s own points count, so a pick-six is zero for the drive.</p>
<p>Field goals, interceptions and lost fumbles match Georgia Tech’s official box scores in all 12 games, and drive points match every final score once two return touchdowns are set aside. Yardage is within 15 yards of official in 11 games; Stanford is 42 yards high.</p>
<h2>Expected points model</h2>
<p>The model uses only what is known at the first snap: field position, clock, score, venue, how possession was gained, and the defense’s strength from earlier games. It was chosen on 2025, trained on 2023–25, then scored once on 2026.</p>
<table class="data-table" id="models"></table>
{fig('cal','Predicted against actual scoring rate, 2026','Ten equal groups of FBS drives, excluding Georgia Tech, with 95% intervals. Three of the ten miss by two to four percentage points.')}
<h2>Drives against expectation</h2>
<p>Georgia Tech averaged {o['act']:.2f} points per drive against {o['xp']:.2f} expected. The difference of −{abs(o['oe']):.2f} has a 95% interval of −{abs(o['ci'][0]):.2f} to +{o['ci'][1]:.2f}, so 12 games cannot rule out ordinary luck.</p>
{fig('stems','Expected and actual points, every drive in order','Each stem runs from expected points (dash) to actual points (dot).',key(('--s1','beat expectation'),('--s2','fell short')),' style="min-width:860px"')}
{fig('games','Points above or below expectation, by opponent','95% intervals from resampling drives within each game. A game has only 9 to 16 drives, so they are wide.')}
<h2>The hypothesis did not hold</h2>
<p>On 2026 FBS drives the models had not seen, total yards explained scoring better than early-down success, explosive plays and drive-killers (negative plays, penalties, turnovers). Part of that is arithmetic, because a touchdown drive has to cover the field. Combining everything worked best, so the three factors still add information.</p>
{fig('hyp','Error when explaining whether a drive scored','Log loss; lower is better.')}
<h2>Four drives</h2><div class="cases" id="cases"></div>
<h2>Limitations</h2>
<ul><li>These are associations, not causes, and not a judgment of players or coaches.</li><li>Season intervals resample whole games. With 12 games they are approximate.</li><li>The model does not know about weather, injuries or a team running out the clock.</li><li>Without lopsided second-half drives, the gap to expectation widens to −{abs(G['competitive']['oe']):.2f} points per drive, still with an interval that includes zero.</li><li>All FCS opponents share one pooled defensive rating.</li></ul>
<h2>Conclusion</h2>
<p>Season totals hide the specific place an offense falls behind. Georgia Tech’s early downs looked ordinary; its third downs did not. The next step is to test whether the third-down gap persists in 2027, since one season cannot separate a real weakness from a bad year.</p>
<h2>Research materials</h2>
<details><summary>all 136 drives</summary><div class="long"><table class="data-table" id="all"></table></div></details>
<div class="case-links"><a href="https://github.com/rcerejo/georgia-tech-drives-2026" target="_blank" rel="noreferrer">repository ↗</a><a href="assets/georgia-tech-drives-2026.csv">drive data (CSV) ↗</a><a href="https://github.com/sportsdataverse/sportsdataverse-data" target="_blank" rel="noreferrer">SportsDataverse ↗</a><a href="https://ramblinwreck.com/boxscore/167" target="_blank" rel="noreferrer">official box score example ↗</a></div>
</main><footer class="shell footer"><span>© 2026 Roshan Cerejo</span><span>analysis portfolio</span></footer><div id="tip" role="status"></div>
<script src="script.js"></script>
<script>{js}</script>
</body>
</html>
'''
open(f'{R}/georgia-tech-drives-2026.html','w',encoding='utf8',newline='\n').write(H)
shutil.copy(f'{A}/site/preview_chart.png',f'{R}/assets/georgia-tech-drives-2026.png'); shutil.copy(f'{A}/data/derived/gt_drives_2026.csv',f'{R}/assets/georgia-tech-drives-2026.csv')
def edit(fn,pairs):
    s=open(f'{R}/{fn}',encoding='utf8',newline='').read()
    if 'georgia-tech-drives-2026' in s: return
    e='\r\n' if '\r\n' in s else '\n'
    for a,b in pairs: a,b=a.replace('\n',e),b.replace('\n',e); assert s.count(a)==1,(fn,a[:50],s.count(a)); s=s.replace(a,b)
    open(f'{R}/{fn}','w',encoding='utf8',newline='').write(s)
h='<h2>analysis</h2></div>'
card=f'<div class="analysis-card"><p class="analysis-label">analysis article</p><h3><a href="georgia-tech-drives-2026.html">where georgia tech’s drives broke down ↗</a></h3><p>Where did Georgia Tech’s 2026 offensive drives stall, after accounting for field position and opponent strength?</p><div class="stack">predictive modeling · sports analytics · python</div><p><strong>finding:</strong> early-down success matched comparable FBS drives (43.7% vs 42.3%), but third-down conversion was 29.5% against 39.2% expected.</p><p class="analysis-why"><strong>why it matters:</strong> season totals can hide the specific situation where an offense falls behind.</p></div>'
edit('index.html',[(h,h+card)])
edit('README.md',[('three applied research write-ups','four applied research write-ups'),('## Research write-ups\n\n','## Research write-ups\n\n- [Where Georgia Tech’s drives broke down](https://rcerejo.github.io/georgia-tech-drives-2026.html) compares every 2026 Georgia Tech drive with expected results for similar FBS drives.\n')])
