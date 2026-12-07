import logging
from app.sockets import sio

def room(mid):
    return f'bowling:{mid}:public'

async def notify(mid):
    try:
        await sio.emit('bowling:updated', {'match_id':str(mid)}, room=room(mid))
    except Exception:
        logging.getLogger('app').exception('Bowling notification failed after commit')
