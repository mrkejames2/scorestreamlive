from app.services.bowling_scoring_service import score

def replace_frame(rolls, frame, balls):
    old=score(rolls)
    if not 1<=frame<=10 or frame>len(old['frames']): raise ValueError('Frame not reached')
    frames=[f['balls'] for f in old['frames']]
    if not frames[frame-1]: raise ValueError('Use scoring keypad for empty frame')
    probe=score([0,0]*(frame-1)+balls)
    target=probe['frames'][frame-1]
    if target['balls']!=balls or not target['complete']: raise ValueError('Enter a complete legal frame')
    frames[frame-1]=balls
    result=[n for f in frames for n in f]
    actual=score(result)
    if [f['balls'] for f in actual['frames'] if f['balls']] != [f for f in frames if f]: raise ValueError('Frame boundaries changed')
    return result
