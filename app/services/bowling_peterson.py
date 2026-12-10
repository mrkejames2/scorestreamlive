"""Peterson lineup boundary rules; scorecards remain position-based."""
def assignment_frame(card):
    if card['complete']:
        raise ValueError('Game complete')
    frame = card['current_frame']
    if card['frames'][-1]['balls']:
        raise ValueError('Finish the current frame before substituting')
    return frame
