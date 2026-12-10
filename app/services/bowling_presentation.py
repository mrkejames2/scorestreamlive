def featured_slot(cards, manual):
    if manual is not None:
        return manual
    return min(range(5), key=lambda i: (cards[i]['current_frame'] or 99, i))

def display_total(cards, overrides):
    from app.services.bowling_points import effective
    return sum(effective(c,o)[0] for c,o in zip(cards,overrides))
