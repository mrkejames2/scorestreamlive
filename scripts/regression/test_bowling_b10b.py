from app.services.bowling_tournament_scoring import card, totals, lineup_at

def run():
    assert card([10]*12,None)['total']==300
    assert card([0]*20,None)['complete']
    assert card([10],None)['frames'][0]['cumulative'] is None
    assert card([5,5]*10+[5],None)['total']==150
    assert card([],0)['complete']
    try: card([1],200)
    except ValueError: pass
    else: raise AssertionError('Conflicting final accepted')
    games=[dict(stage='qualifying',card=card([],n),outcome=o) for n,o in [(215,'win'),(184,'loss'),(198,'win'),(206,'tie')]]
    games.append(dict(stage='qualifying',card=card([10],None),outcome=None))
    games.append(dict(stage='quarterfinal',card=card([],300),outcome='win'))
    t=totals(games,20,10)
    assert (t['scratch'],t['bonus'],t['total'],t['average'],t['completed'])==(803,50,853,200.75,4)
    assert (t['win'],t['loss'],t['tie'])==(2,1,1)
    games[0]['outcome']=None
    assert totals(games,20,10)['pending_outcomes']==1
    assert totals(games,20,10)['bonus']==30
    a=[dict(slot=i,effective_frame=1,player_id=i) for i in range(5)]+[dict(slot=0,effective_frame=6,player_id=5)]
    assert lineup_at(a,5)==[0,1,2,3,4] and lineup_at(a,6)==[5,1,2,3,4]
    print('B10-B scoring, bonus, pending results and lineup history PASS')
if __name__=='__main__': run()
