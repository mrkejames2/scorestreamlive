"""Pure ten-pin scoring, including partial games."""
def score(rolls):
    rolls = list(rolls)
    if any(type(n) is not int or not 0 <= n <= 10 for n in rolls):
        raise ValueError('Pins must be integers from 0 to 10')
    frames = []; i = 0; total = 0; pending = False; available = 10
    for f in range(1, 11):
        start = i; balls = []; limit = 10; done = False
        while i < len(rolls) and not done:
            n = rolls[i]
            if n > limit: raise ValueError('Pin count exceeds standing pins')
            balls.append(n); i += 1
            if f < 10:
                done = balls[0] == 10 or len(balls) == 2
                limit = 10 - n
            elif len(balls) == 1:
                limit = 10 if n == 10 else 10-n
            elif len(balls) == 2:
                done = balls[0] != 10 and sum(balls) < 10
                limit = 10 if balls[0] != 10 or n == 10 else 10-n
            else: done = True
        value = None
        if done:
            if f == 10: value = sum(balls)
            elif balls[0] == 10:
                if len(rolls) >= start+3: value = sum(rolls[start:start+3])
            elif sum(balls) == 10:
                if len(rolls) >= start+3: value = 10+rolls[start+2]
            else: value = sum(balls)
        if value is None: pending = True
        if not pending: total += value
        frames.append(dict(frame=f, balls=balls, complete=done, score=value, cumulative=None if pending else total))
        if not done:
            available = limit; break
    if i != len(rolls): raise ValueError('Extra rolls after game completion')
    complete = len(frames)==10 and frames[-1]['complete']
    current = None if complete else frames[-1]['frame']
    return dict(frames=frames, total=total, complete=complete, current_frame=current, available_pins=None if complete else available)
