from app.services.bowling_scoring_service import score

def card(rolls, final):
    s=score(rolls)
    if final is not None:
        if rolls: raise ValueError('Manual final conflicts with rolls')
        s.update(total=final,complete=True,current_frame=None,available_pins=None)
    return dict(s,manual_final=final)

def totals(games, win, tie):
    q=[g for g in games if g['stage']=='qualifying']
    complete=[g for g in q if g['card']['complete']]
    scratch=sum(g['card']['total'] for g in complete)
    record={k:sum(g['outcome']==k for g in complete) for k in ('win','loss','tie')}
    bonus=record['win']*win+record['tie']*tie
    return dict(scratch=scratch,bonus=bonus,total=scratch+bonus,average=round(scratch/len(complete),2) if complete else None,completed=len(complete),pending_outcomes=sum(g['outcome'] is None for g in complete),**record)

def lineup_at(assignments,frame):
    result=[None]*5
    for a in sorted(assignments,key=lambda a:a['effective_frame']):
        if a['effective_frame']<=frame: result[a['slot']]=a['player_id']
    return result
