'use strict';
let manual={home:null,away:null}, rotationKey='';
function petersonMarks(b){return b.map((n,i)=>i===1&&b[0]!==10&&b[0]+n===10||i===2&&b[0]===10&&b[1]!==10&&b[1]+n===10?'/':n===10?'X':n===0?'-':String(n)).join(' ')}
async function pChange(game,side,slot,action,extra={}){await api('matches/'+mid,'PATCH',{expected_version:state.version,game,slot,side,action,...extra});await load()}
async function editBowlingFrame(game,side,slot,fr){const v=prompt('Enter complete frame as pins separated by commas (strike = 10, spare example = 7,3)',fr.balls.join(','));if(v===null)return;if(!/^\s*\d+(\s*,\s*\d+){0,2}\s*$/.test(v))throw Error('Enter one to three pin counts');await pChange(game,side,slot,'frame',{frame:fr.frame,balls:v.split(',').map(Number)})}
function activeSlot(cards){return cards.map((s,i)=>({i,f:s.current_frame??99})).sort((a,b)=>a.f-b.f||a.i-b.i)[0].i}
// B07-A-HF3: Clear an individual Peterson scorecard
async function clearPetersonBowler(game, side, slot, who) {
    const team = side === 'home' ? state.home : state.away;

    const gameName = game === 'peterson1'
        ? 'Peterson 1'
        : 'Peterson 2';

    const message =
        'Clear all scores for ' + who + '?\\n\\n' +
        'Team: ' + team + '\\n' +
        'Game: ' + gameName + '\\n\\n' +
        'All recorded balls and any manual final score ' +
        'for this bowler will be removed.\\n\\n' +
        'Other bowlers and games will not be affected.\\n' +
        'This action cannot be undone.';

    if (!window.confirm(message)) return;

    await pChange(game, side, slot, 'clear');

    manual[side] = null;

    renderPeterson(game);

    $('status').textContent =
        who + ' scorecard cleared successfully';
}

// B07-A-HF5: Home Peterson manual finals
function renderHomePetersonFinal(game,slot,row,c){

    const recorded =
        state.games[game].rolls.home[slot].length > 0;

    const saved = c.manual_final;

    const panel = el('div',null,row);
    panel.className = 'peterson-manual-hf5';

    const input = el('input',null,panel);

    input.type = 'number';
    input.min = '0';
    input.max = '300';
    input.step = '1';
    input.inputMode = 'numeric';
    input.placeholder = 'Manual final (0-300)';
    input.value = saved ?? '';
    input.disabled = recorded;

    input.setAttribute(
        'aria-label',
        'Home bowler '+(slot+1)+' manual final'
    );

    button(panel,'Save manual final',async()=>{

        const value = input.value.trim();

        if(!/^\d+$/.test(value)||Number(value)>300){
            throw Error('Enter a whole number from 0-300');
        }

        manual.home = null;

        await pChange(
            game,'home',slot,'peterson_final',
            {pins:Number(value)}
        );

        $('status').textContent =
            'Home manual final saved';

    },recorded);

    if(saved!=null){

        button(panel,'Clear manual final',async()=>{

            if(!confirm(
                'Clear this bowler manual final?'
            )) return;

            manual.home = null;

            await pChange(
                game,'home',slot,'peterson_final',
                {pins:null}
            );

        });

        el('small','MANUAL FINAL: '+saved,panel);
    }
}

function renderPeterson(game){
 if(rotationKey!==mid+game){rotationKey=mid+game;manual={home:null,away:null}}
 $('heading').textContent=state.home+' vs '+state.away;const startingEditable=renderB08Lineup(game);const root=$('cards');root.replaceChildren();
 const label=i=>state.visitor_labels==='alpha'?'ABCDE'[i]:String(i+1);
 for(const side of ['home','away']){
  const cards=state.scorecards[game][side], auto=activeSlot(cards), slot=manual[side]??auto,s=cards[slot], card=el('div',null,root);card.className='card';
  const saved=state.games[game].opponent, opponent=saved.map((o,i)=>state.games[game].rolls.away[i].length?null:o);
  const total=cards.reduce((a,b,i)=>a+(side==='away'&&opponent[i]!==null?opponent[i]:b.total),0);
  el('h3',(side==='home'?state.home:state.away)+' — '+total,card);
  button(card,manual[side]===null?'Auto rotation ✓':'Resume auto rotation',async()=>{manual[side]=null;renderPeterson(game)});
  for(let i=0;i<5;i++){
   const c=cards[i],row=el('div',null,card),who=side==='home'?name(assigned(game,i,c.current_frame??10)):'Bowler '+label(i);
   button(row,`${slot===i?'▶ ':''}${who} — ${side==='away'&&opponent[i]!==null?opponent[i]:c.total} · ${c.manual_final!=null?'MANUAL FINAL':c.complete?'FINAL':'F'+c.current_frame}`,async()=>{manual[side]=i;renderPeterson(game)});
   const hasRecordedScores =
       state.games[game].rolls[side][i].length > 0 ||
       (side === 'away' && saved[i] !== null);

   const clearButton = button(
       row,
       'Clear Bowler',
       () => clearPetersonBowler(game, side, i, who),
       !hasRecordedScores
   );

   clearButton.classList.add('clear-bowler-hf3');

   if(side==='home'){
    renderHomePetersonFinal(game,i,row,c);
    if(!startingEditable){const sel=el('select',null,row);options(sel,[['','Choose bowler'],...state.players.map(p=>[p.id,p.name])]);
    button(row,'Assign / substitute',async()=>{if(sel.value){await api('setup/'+mid+'/assignment','POST',{expected_version:state.version,game,slot:i,player_id:sel.value});await load()}},c.complete||!!c.frames.at(-1).balls.length);}
   }else{
    const input=el('input',null,row);input.type='number';input.min=0;input.max=300;input.placeholder='Manual final (unplayed only)';input.value=saved[i]??'';input.disabled=!!state.games[game].rolls.away[i].length;if(input.disabled&&saved[i]!==null)el('small','Saved manual score ignored: live scoring active',row);
    button(row,'Save manual final',async()=>{if(input.value!==''&&(!/^\d+$/.test(input.value)||Number(input.value)>300))throw Error('Enter 0–300');await pChange(game,side,i,'opponent',{pins:input.value===''?null:Number(input.value)})},input.disabled);if(saved[i]!==null)button(row,'Clear manual final',()=>pChange(game,side,i,'opponent',{pins:null}));
   }
  }
  el('h3',`Bowler ${label(slot)} · ${s.complete?'Complete':'Frame '+s.current_frame}`,card);
  if(side==='home')button(card,'Set featured bowler',async()=>{await api('setup/'+mid+'/featured','PATCH',{expected_version:state.version,slot});await load()});
  const frames=el('div',null,card);frames.className='frames';
  for(let f=1;f<=10;f++){const fr=s.frames.find(x=>x.frame===f),cell=el('div',null,frames);cell.className='frame'+(f===s.current_frame?' current':'');el('strong',String(f),cell);if(side==='home')el('small',name(assigned(game,slot,f)),cell);el('div',petersonMarks(fr?.balls||[])||'—',cell);el('div',fr?.cumulative??'—',cell);if(fr?.balls.length)button(cell,'Edit',()=>editBowlingFrame(game,side,slot,fr))}
  const keys=el('div',null,card);keys.className='keys';const blocked=s.complete||s.manual_final!=null||side==='home'&&!assigned(game,slot,s.current_frame??10);
  const enter=async n=>{const before=s.current_frame;await pChange(game,side,slot,'roll',{pins:n});if(state.scorecards[game][side][slot].current_frame!==before){manual[side]=null;renderPeterson(game)}};
  for(let n=0;n<=10;n++)button(keys,n===10?'X':String(n),()=>enter(n),blocked||n>s.available_pins);
  const b=s.frames.at(-1).balls;button(keys,'/',()=>enter(s.available_pins),blocked||!(b.length===1&&b[0]!==10||s.current_frame===10&&b.length===2&&b[0]===10&&b[1]!==10));
  button(card,'Undo selected bowler',()=>pChange(game,side,slot,'undo'),!state.games[game].rolls[side][slot].length);
 }
}
