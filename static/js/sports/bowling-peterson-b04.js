'use strict';
let manual={home:null,away:null}, rotationKey='';
function petersonMarks(b){return b.map((n,i)=>i===1&&b[0]!==10&&b[0]+n===10||i===2&&b[0]===10&&b[1]!==10&&b[1]+n===10?'/':n===10?'X':n===0?'-':String(n)).join(' ')}
async function pChange(game,side,slot,action,extra={}){await api('matches/'+mid,'PATCH',{expected_version:state.version,game,slot,side,action,...extra});await load()}
async function editBowlingFrame(game,side,slot,fr){const v=prompt('Enter complete frame as pins separated by commas (strike = 10, spare example = 7,3)',fr.balls.join(','));if(v===null)return;if(!/^\s*\d+(\s*,\s*\d+){0,2}\s*$/.test(v))throw Error('Enter one to three pin counts');await pChange(game,side,slot,'frame',{frame:fr.frame,balls:v.split(',').map(Number)})}
function activeSlot(cards){return cards.map((s,i)=>({i,f:s.current_frame??99})).sort((a,b)=>a.f-b.f||a.i-b.i)[0].i}
function renderPeterson(game){
 if(rotationKey!==mid+game){rotationKey=mid+game;manual={home:null,away:null}}
 $('heading').textContent=state.home+' vs '+state.away;$('lineup').replaceChildren();const root=$('cards');root.replaceChildren();
 const label=i=>state.visitor_labels==='alpha'?'ABCDE'[i]:String(i+1);
 for(const side of ['home','away']){
  const cards=state.scorecards[game][side], auto=activeSlot(cards), slot=manual[side]??auto,s=cards[slot], card=el('div',null,root);card.className='card';
  const saved=state.games[game].opponent, opponent=saved.map((o,i)=>state.games[game].rolls.away[i].length?null:o);
  const total=cards.reduce((a,b,i)=>a+(side==='away'&&opponent[i]!==null?opponent[i]:b.total),0);
  el('h3',(side==='home'?state.home:state.away)+' — '+total,card);
  button(card,manual[side]===null?'Auto rotation ✓':'Resume auto rotation',async()=>{manual[side]=null;renderPeterson(game)});
  for(let i=0;i<5;i++){
   const c=cards[i],row=el('div',null,card),who=side==='home'?name(assigned(game,i,c.current_frame??10)):'Bowler '+label(i);
   button(row,`${slot===i?'▶ ':''}${who} — ${side==='away'&&opponent[i]!==null?opponent[i]:c.total} · ${side==='away'&&opponent[i]!==null?'MANUAL FINAL':c.complete?'FINAL':'F'+c.current_frame}`,async()=>{manual[side]=i;renderPeterson(game)});
   if(side==='home'){
    const sel=el('select',null,row);options(sel,[['','Choose bowler'],...state.players.map(p=>[p.id,p.name])]);
    button(row,'Assign / substitute',async()=>{if(sel.value){await api('setup/'+mid+'/assignment','POST',{expected_version:state.version,game,slot:i,player_id:sel.value});await load()}},c.complete||!!c.frames.at(-1).balls.length);
   }else{
    const input=el('input',null,row);input.type='number';input.min=0;input.max=300;input.placeholder='Manual final (unplayed only)';input.value=saved[i]??'';input.disabled=!!state.games[game].rolls.away[i].length;if(input.disabled&&saved[i]!==null)el('small','Saved manual score ignored: live scoring active',row);
    button(row,'Save manual final',async()=>{if(input.value!==''&&(!/^\d+$/.test(input.value)||Number(input.value)>300))throw Error('Enter 0–300');await pChange(game,side,i,'opponent',{pins:input.value===''?null:Number(input.value)})},input.disabled);if(saved[i]!==null)button(row,'Clear manual final',()=>pChange(game,side,i,'opponent',{pins:null}));
   }
  }
  el('h3',`Bowler ${label(slot)} · ${s.complete?'Complete':'Frame '+s.current_frame}`,card);
  if(side==='home')button(card,'Set featured bowler',async()=>{await api('setup/'+mid+'/featured','PATCH',{expected_version:state.version,slot});await load()});
  const frames=el('div',null,card);frames.className='frames';
  for(let f=1;f<=10;f++){const fr=s.frames.find(x=>x.frame===f),cell=el('div',null,frames);cell.className='frame'+(f===s.current_frame?' current':'');el('strong',String(f),cell);if(side==='home')el('small',name(assigned(game,slot,f)),cell);el('div',petersonMarks(fr?.balls||[])||'—',cell);el('div',fr?.cumulative??'—',cell);if(fr?.balls.length)button(cell,'Edit',()=>editBowlingFrame(game,side,slot,fr))}
  const keys=el('div',null,card);keys.className='keys';const blocked=s.complete||side==='home'&&!assigned(game,slot,s.current_frame??10);
  const enter=async n=>{const before=s.current_frame;await pChange(game,side,slot,'roll',{pins:n});if(state.scorecards[game][side][slot].current_frame!==before){manual[side]=null;renderPeterson(game)}};
  for(let n=0;n<=10;n++)button(keys,n===10?'X':String(n),()=>enter(n),blocked||n>s.available_pins);
  const b=s.frames.at(-1).balls;button(keys,'/',()=>enter(s.available_pins),blocked||!(b.length===1&&b[0]!==10||s.current_frame===10&&b.length===2&&b[0]===10&&b[1]!==10));
  button(card,'Undo selected bowler',()=>pChange(game,side,slot,'undo'),!state.games[game].rolls[side][slot].length);
 }
}
