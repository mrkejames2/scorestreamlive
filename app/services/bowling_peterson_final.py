"""Effective Peterson scorecard presentation."""

from app.services.bowling_scoring_service import score


def peterson_card(game, side, slot):
    rolls = game["rolls"][side][slot]
    card = score(rolls)

    if side == "home":
        final = game.get("home_finals", [None] * 5)[slot]
    else:
        final = game["opponent"][slot]

    if rolls:
        final = None

    card["manual_final"] = final

    if final is not None:
        card["total"] = final
        card["complete"] = True
        card["current_frame"] = None
        card["available_pins"] = 0

    return card
