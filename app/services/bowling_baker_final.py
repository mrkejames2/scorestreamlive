"""B07-A-HF4: Baker manual final scores.

Baker games reuse unused opponent-score slots:
    slot 0: home manual final
    slot 1: visitor manual final

Peterson storage semantics remain unchanged.
"""

from app.services.bowling_scoring_service import score


def manual_final(game, side):
    slot = 0 if side == "home" else 1

    if game["rolls"][side][0]:
        return None

    return game["opponent"][slot]


def baker_card(game, side):
    card = score(game["rolls"][side][0])
    final = manual_final(game, side)

    card["manual_final"] = final

    if final is not None:
        card["total"] = final
        card["complete"] = True
        card["current_frame"] = None
        card["available_pins"] = 0

    return card
