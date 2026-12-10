'use strict';
// Reuse the committed scoring API and renderers; no client score calculation.
const mobileControl=$('control'), mobileMain=mobileControl.parentElement;
const setupSections=[...mobileMain.children].filter(n=>n.tagName==='SECTION'&&n!==mobileControl);
const broadcastSection=mobileControl.querySelector('section');
const nav=el('nav',null,mobileControl);nav.className='b07-nav';
const quick=el('div',null,mobileControl);quick.id='b07-quick';
mobileControl.insertBefore(quick,$('cards'));
let b07Tab='Score',b07Side='home',b07Last=null,b07Lock=0,b07Match=null;
const tabs={};
for(const t of ['Score','Broadcast','Setup']){const b=el('button',t,nav);b.type='button';b.onclick=()=>{if(!busy){b07Tab=t;b07Paint()}};tabs[t]=b;}
function b07Paint(){
 if(!state||mobileControl.hidden)return;
 if(b07Match!==mid){b07Match=mid;b07Tab='Score';b07Side='home';b07Last=null;}
 mobileMain.classList.add('b07-open');mobileMain.dataset.tab=b07Tab;
 for(const [t,b] of Object.entries(tabs))b.setAttribute('aria-pressed',String(t===b07Tab));
 for(const n of setupSections)n.hidden=b07Tab!=='Setup';
 broadcastSection.hidden=b07Tab!=='Broadcast';$('lineup').hidden=b07Tab!=='Setup';$('cards').hidden=b07Tab!=='Setup';quick.hidden=b07Tab!=='Score';
 if(b07Tab!=='Score')return;
 quick.replaceChildren();const game=$('game').value, pet=game.startsWith('peterson');
 const cards=state.scorecards[game];const label=i=>state.visitor_labels==='alpha'?'ABCDE'[i]:String(i+1);
 const override=i=>pet&&!state.games[game].rolls.away[i].length&&state.games[game].opponent[i]!=null;
 const slotFor=side=>{if(!pet)return 0;const m=manual[side];if(m!==null)return m;return cards[side].map((c,i)=>({c,i})).filter(({c,i})=>!c.complete&&!(side==='away'&&override(i))).sort((a,b)=>a.c.current_frame-b.c.current_frame||a.i-b.i)[0]?.i??0;};
 const who=(side,slot,c)=>{if(!pet&&c.manual_final!=null)return 'Manual final';const f=c.current_frame??10;const pos=pet?slot:(f-1)%5;return side==='home'?name(assigned(game,pos,f)):'Bowler '+label(pos);};
 const points=el('div',state.match_points.points.join(' – ')+' match points',quick);points.className='b07-points';
 const switches=el('div',null,quick);switches.className='b07-switch';
 for(const side of ['home','away']){const slot=slotFor(side),c=cards[side][slot];const total=cards[side].reduce((a,v,i)=>a+(side==='away'&&override(i)?state.games[game].opponent[i]:v.total),0);const b=el('button',state[side]+' · '+total+'\n'+who(side,slot,c),switches);b.type='button';b.setAttribute('aria-pressed',String(side===b07Side));b.onclick=()=>{if(!busy){b07Side=side;b07Paint()}};}
 const panels=el('div',null,quick);panels.className='b07-panels';
 for(const side of ['home','away']){
 const slot=slotFor(side),c=cards[side][slot],p=el('div',null,panels);p.className='b07-panel';p.dataset.side=side;p.classList.toggle('selected',side===b07Side);
 el('strong',state[side]+' — '+who(side,slot,c),p);el('div',c.manual_final!=null?'Manual final: '+c.total:c.complete?'Complete':side==='away'&&override(slot)?'Manual final':'Frame '+c.current_frame+' · Ball '+((c.frames.at(-1)?.balls.length??0)+1)+' · Score '+c.total,p);
 if(pet){const select=el('select',null,p);select.setAttribute('aria-label',side+' bowler');options(select,[['auto','Auto rotation'],...cards[side].map((v,i)=>[String(i),who(side,i,v)+' · '+v.total])],manual[side]===null?'auto':String(manual[side]));select.onchange=()=>{if(!busy){manual[side]=select.value==='auto'?null:Number(select.value);b07Paint()}};}
 const frames=el('div',null,p);frames.className='b07-frames';for(let f=1;f<=10;f++){const fr=c.frames.find(x=>x.frame===f),cell=el('button',f+'\n'+(petersonMarks(fr?.balls||[])||'–')+'\n'+(fr?.cumulative??'–'),frames);cell.type='button';cell.disabled=!fr?.balls.length;cell.classList.toggle('current',f===c.current_frame);cell.onclick=()=>run(()=>editBowlingFrame(game,side,slot,fr));}
 const keys=el('div',null,p);keys.className='b07-keys';const blocked=c.complete||(side==='away'&&override(slot))||(side==='home'&&!assigned(game,pet?slot:((c.current_frame??10)-1)%5,c.current_frame??10));
 const balls=c.frames.at(-1)?.balls||[];const spare=balls.length===1&&balls[0]!==10||c.current_frame===10&&balls.length===2&&balls[0]===10&&balls[1]!==10;
 for(const n of [7,8,9,4,5,6,1,2,3,0,10,11]){const b=el('button',n===10?'X':n===11?'/':String(n),keys);b.type='button';b.disabled=blocked||(n===11?!spare:n>c.available_pins);b.onclick=()=>{if(busy||performance.now()<b07Lock)return;b07Lock=performance.now()+350;run(async()=>{await pChange(game,side,slot,'roll',{pins:n===11?c.available_pins:n});b07Last={mid,game,side,slot,version:state.version};if(pet&&state.scorecards[game][side][slot].current_frame!==c.current_frame)manual[side]=null;b07Paint();});};}
 const undo=el('button','Undo last entry',p);undo.type='button';undo.disabled=!(b07Last&&b07Last.mid===mid&&b07Last.game===game&&b07Last.side===side&&b07Last.version===state.version);undo.onclick=()=>run(async()=>{const last=b07Last;if(!last||last.version!==state.version)return;await pChange(game,side,last.slot,'undo');if(pet)manual[side]=last.slot;b07Last=null;b07Paint()});
 el('small','Tap a recorded frame to edit. Earlier undo is available in Setup.',p);
 }
}
const b07Render=render;render=function(){b07Render();b07Paint()};
const b07Run=run;run=async function(fn){if(busy)return;mobileMain.classList.add('b07-busy');try{await b07Run(fn)}finally{mobileMain.classList.remove('b07-busy')}};
let b07Game=$('game').value;const b07Change=$('game').onchange;$('game').onchange=()=>{if(busy||!confirm('Switch scoring game?')){$('game').value=b07Game;return;}b07Game=$('game').value;b07Last=null;b07Change();};
