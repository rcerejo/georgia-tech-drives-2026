"""Preview image for the article. Usage: DERIVED_DIR"""
import sys,json; import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
T=json.load(open(f'{sys.argv[1]}/third.json')); N,G,M='#003057','#d9c67c','#8fa6ba'
plt.rcParams['font.family']=['Arial','DejaVu Sans']; f=plt.figure(figsize=(12,12),facecolor=N,dpi=100); a=f.add_axes([.07,.17,.86,.50],facecolor=N)
for i,b in enumerate(T['buckets']):
    for x,v,c,w in((i-.2,b['gt'],G,'bold'),(i+.2,b['exp'],M,'normal')):
        a.bar(x,v,.37,color=c); a.text(x,v+.012,f'{v:.0%}',ha='center',color='white',size=24,weight=w)
    a.text(i,-.05,b['b'].replace('-','–')+' yards to go',ha='center',va='top',color='white',size=19,weight='bold'); a.text(i,-.095,f"{b['conv']} of {b['n']}",ha='center',va='top',color='#c3d0dc',size=17)
a.set_ylim(0,.74); a.set_xlim(-.5,3.5); a.axis('off'); a.plot([-.5,3.5],[0,0],color='#c3d0dc',lw=1.5)
f.text(.07,.885,'Georgia Tech’s 2026 drives\nstalled on third down',color='white',size=43,weight='bold',va='center',linespacing=1.1)
f.text(.07,.785,f"{T['conv']} conversions on {T['n']} tries ({T['rate']:.1%}), {T['rank'][0]}th of {T['rank'][1]} FBS offenses",color='#dfe6ec',size=22)
f.text(.07,.715,'■',color=G,size=24); f.text(.10,.717,'Georgia Tech',color='white',size=20); f.text(.29,.715,'■',color=M,size=24); f.text(.32,.717,'Expected from distance, field position and defense',color='white',size=20)
f.text(.07,.035,'Regular season, 12 games. Overall gap 9.7 points, 95% interval 1.9 to 16.5.\nData: ESPN play-by-play via SportsDataverse.',color='#c3d0dc',size=16,linespacing=1.4)
f.savefig('site/preview_chart.png',facecolor=N)
