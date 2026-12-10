from pathlib import Path
import subprocess

def git(*a): return subprocess.check_output(['git',*a],text=True).strip()
if git('branch','--show-current')!='dev/bowling' or git('rev-parse','--short=7','HEAD')!='f5ee999': raise SystemExit('Expected uncommitted B04 on f5ee999')
changes={}
def patch(file,old,new):
    p=Path(file); s=changes.get(p,p.read_text())
    if s.count(old)!=1: raise SystemExit('Anchor mismatch: '+file+' '+old[:80])
    changes[p]=s.replace(old,new,1)
p='app/services/bowling_match_service.py'
patch(p,"('away',1 if baker else 0)","('away',1 if baker else 5)")
patch(p,"'away':[[]] if baker else []","'away':[[] for _ in range(1 if baker else 5)]")
p='app/schemas/bowling.py'
patch(p,"'opponent','lineup'","'opponent','lineup','frame'")
patch(p,'    index: int|None=None','    index: int|None=None\n    frame: int|None=Field(default=None,ge=1,le=10)\n    balls: list[StrictInt]|None=Field(default=None,max_length=3)')
p='app/api/bowling.py'
patch(p,"            if data.action=='roll': rolls.append(data.pins)","""            if data.action=='frame':
                from app.services.bowling_rotation import replace_frame
                if data.frame is None or data.balls is None: raise ValueError('Frame and balls required')
                rolls[:]=replace_frame(rolls,data.frame,data.balls)
            elif data.action=='roll': rolls.append(data.pins)""")
# preserve old correction checks; full-frame replacement preserves attribution by frame
p='static/js/sports/bowling-b02.js'
patch(p,"for(const n of fr?.balls||[]){const index=idx++;button(cell,String(n),async()=>{const v=prompt('Correct roll (0–10)',String(n));if(v!==null&&/^\\d+$/.test(v))await change(side,'correct',{index,pins:Number(v)})})}","if(fr?.balls.length)button(cell,'Edit',()=>editBowlingFrame(game,side,0,fr));")
p='templates/sports/bowling_b02.html'
patch(p,'bowling-b02.js?v=B04','bowling-b02.js?v=B04-R2')
patch(p,'bowling-peterson-b04.js?v=B04','bowling-peterson-b04.js?v=B04-R2')
for p,s in changes.items():
    if p.suffix=='.py': compile(s,str(p),'exec')
for p,s in changes.items(): p.write_text(s)
print('B04-R2 applied')
