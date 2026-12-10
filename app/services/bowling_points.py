from app.services.bowling_scoring_service import score
from app.services.bowling_baker_final import manual_final
from app.services.bowling_peterson_final import peterson_card

def effective(card, override):
    if override is not None and not any(f['balls'] for f in card['frames']):
        return override, True
    return card['total'], card['complete']

def match_points(games):
    results={}; categories=[]
    def award(key,a,b,p,ready):
        points=[0,0] if not ready else [p,0] if a>b else [0,p] if b>a else [p/2,p/2]
        categories.append(dict(key=key,home=a,away=b,available=p,complete=ready,points=points))
    for kind in ('baker1','baker2','peterson1','peterson2'):
        g=games[kind]; baker=kind.startswith('baker')
        if baker:
            h=[effective(
                score(g['rolls']['home'][0]),
                manual_final(g,'home')
            )]
            a=[effective(
                score(g['rolls']['away'][0]),
                manual_final(g,'away')
            )]
        else:
            h=[
                effective(peterson_card(g,'home',i),None)
                for i in range(5)
            ]
            a=[
                effective(peterson_card(g,'away',i),None)
                for i in range(5)
            ]
        rows=[dict(home=x[0],away=y[0],complete=x[1] and y[1],home_complete=x[1],away_complete=y[1]) for x,y in zip(h,a)]
        start=len(categories)
        if not baker:
            for i,r in enumerate(rows): award(kind+'_'+str(i+1),r['home'],r['away'],1,r['complete'])
        ht=sum(x[0] for x in h); at=sum(x[0] for x in a); done=all(r['complete'] for r in rows)
        award(kind,ht,at,4,done)
        results[kind]=dict(home=ht,away=at,complete=done,rows=rows,points=[sum(c['points'][i] for c in categories[start:]) for i in range(2)])
    for prefix in ('baker','peterson'):
        x,y=results[prefix+'1'],results[prefix+'2']; award(prefix+'_combined',x['home']+y['home'],x['away']+y['away'],2,x['complete'] and y['complete'])
    points=[sum(c['points'][i] for c in categories) for i in range(2)]
    decided=sum(c['available'] for c in categories if c['complete'])
    return dict(games=results,categories=categories,points=points,decided=decided,complete=decided==30,pinfall=[sum(g[k] for g in results.values()) for k in ('home','away')])
