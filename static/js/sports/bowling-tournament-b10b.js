'use strict';
(()=>{
const id=location.pathname.split('/').filter(Boolean)[2];if(!id)return;
const $=id=>document.getElementById(id), root=$('tournament-controls'), url='/api/bowling/tournaments/'+encodeURIComponent(id);
let t,busy=false,tab='score',side='home';
function el(tag,text,parent){const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;}
function button(parent,label,fn,disabled=false){const b=el('button',label,parent);b.type='button';b.disabled=disabled;b.onclick=fn;return b;}
async function api(options={}){const r=await fetch(url,{cache:'no-store',...options});if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(typeof d.detail==='string'?d.detail:'Request failed '+r.status);}return r.json();}
async function load(){t=await api();render();}
async function decide(decision,seed=null){if(busy||!confirm('Confirm official round result? This locks completed round scores.'))return;busy=true;root.inert=true;try{const r=await fetch(url+'/round',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({expected_version:t.version,decision,seed})});if(!r.ok){const d=await r.json();throw Error(d.detail||'Round update failed');}await load();$('status').textContent='Round saved';}catch(e){$('status').textContent=e.message;}finally{busy=false;root.inert=false;}}
async function change(action,extra={}){if(busy)return;busy=true;root.inert=true;$('status').textContent='Saving…';try{await api({method:'PATCH',headers:{'Content-Type':'application/json'},body:JSON.stringify({expected_version:t.version,game_id:t.state.active_game,action,...extra})});await load();$('status').textContent='Saved';}catch(e){$('status').textContent=e.message;try{await load();}catch{}}finally{busy=false;root.inert=false;}}
function lineup(g,frame){const a=Array(5).fill('');for(const x of g.assignments)if(x.effective_frame<=frame)a[x.slot]=x.player_id;return a;}
function name(pid){return t.players.find(p=>p.id===pid)?.name||'Unassigned';}
function select(parent,values,selected){const s=el('select','',parent);for(const [v,l] of values){const o=el('option',l,s);o.value=v;}s.value=selected;return s;}
function marks(b){return b.map((n,i)=>{if(i===0)return n===10?'X':n===0?'–':String(n);if(i===1&&b[0]!==10&&b[0]+n===10)return '/';if(i===2&&b[0]===10&&b[1]!==10&&b[1]+n===10)return '/';return n===10?'X':n===0?'–':String(n);}).join(' ');}
function renderOpponent(g){
 const c=g.opponent_card;

 el('h2',(g.opponent||'Opponent')+' — '+c.total,root);

 if(!g.opponent){
   button(root,'Set opposing school',()=>{
     tab='setup';render();
   });
 }

 el('p',c.complete?'Game complete':'Frame '+c.current_frame,root);

 const frames=el('div','',root);
 frames.className='t10-frames';

 for(let i=1;i<=10;i++){
   const f=c.frames.find(f=>f.frame===i);
   const cell=el('div','',frames);
   el('small',i,cell);
   el('strong',marks(f?.balls||[]),cell);
   el('span',f?.cumulative??(f?.complete?'…':''),cell);

   if(f?.balls.length&&g.opponent_final===null){
     button(cell,'Edit',()=>{
       const v=prompt('Enter pins separated by commas',f.balls.join(','));
       if(v!==null&&/^\\s*\\d+(\\s*,\\s*\\d+){0,2}\\s*$/.test(v)){
         change('opponent_frame',{
           frame:i,balls:v.split(',').map(Number)
         });
       }
     });
   }
 }

 if(!c.complete){
   const pad=el('div','',root);
   pad.className='t10-pad';

   for(let n=0;n<=10;n++){
     button(pad,n===10?'10 / X':String(n),
       ()=>change('opponent_roll',{pins:n}),
       n>c.available_pins);
   }
 }

 button(root,'Undo opponent ball',()=>{
   change('opponent_undo');
 },!g.opponent_rolls.length);

 if(c.complete&&g.card.complete){
   el('h3','Result: '+g.outcome.toUpperCase(),root);
 }

 button(root,'Return to '+t.home,()=>{
   side='home';render();
 });
}

function render(){
 $('create').hidden=true;$('resume').hidden=true;$('detail').hidden=false;$('heading').textContent=t.name+' — '+t.home;$('meta').textContent=t.event_date;
 root.replaceChildren();const g=t.games.find(g=>g.id===t.state.active_game),c=g.card, q=t.totals;
 const nav=el('div','',root);nav.className='t10-nav';const picker=select(nav,t.games.map(g=>[g.id,g.stage+' '+g.number]),g.id);picker.onchange=()=>change('active',{game_id:picker.value});button(nav,'Refresh',()=>load().catch(e=>$('status').textContent=e.message));
 const tabs=el('div','',root);tabs.className='t10-nav';for(const x of ['score','setup','summary','broadcast'])button(tabs,x.toUpperCase(),()=>{tab=x;render();},tab===x);
 el('p',`Scratch ${q.scratch} · Bonus +${q.bonus} · Total ${q.total} · ${q.win}–${q.loss}–${q.tie} (W–L–T)`,root);
 if(tab==='broadcast'){
  const link=new URL('/bowling/tournaments/overlay/'+id,location.origin).href;
  el('p','Broadcast: '+t.state.broadcast_mode+' · follows selected game',root);
  for(const [mode,label] of [['live','Live Game'],['summary','Tournament Summary'],['hidden','Hide Overlay']])button(root,label,()=>change('broadcast',{broadcast_mode:mode}));
  button(root,'Copy Overlay Link',async()=>{try{await navigator.clipboard.writeText(link);$('status').textContent='Copied';}catch{prompt('Copy overlay URL',link);}});
  button(root,'Open Overlay',()=>window.open(link,'_blank','noopener'));return;
 }
 if(tab==='summary'){
  el('p',`${q.completed}/${t.qualifying_games} complete · Average ${q.average??'—'} · ${q.pending_outcomes} results pending`,root);
  const table=el('table','',root);for(const row of [['Game','Home','Opponent','Score','Result','Bonus'],...t.games.map(g=>[g.stage+' '+g.number,g.card.complete?g.card.total:'—',
    g.opponent||'Unassigned',
    g.opponent_card.complete?g.opponent_card.total:'—',
    g.outcome||'Pending',g.stage==='qualifying'&&g.outcome?(g.outcome==='win'?t.win_bonus:g.outcome==='tie'?t.tie_bonus:0):'—'])]){const tr=el('tr','',table);for(const v of row)el('td',v,tr);}
  for(const [stage,r] of Object.entries(t.rounds))if(stage!=='qualifying'&&t.games.some(g=>g.stage===stage))el('p',`${stage}: ${r.pins} home / ${r.opponent_pins} opponent · ${r.completed}/2 · ${t.state.round_results[stage]||'Pending'}`,root);
  const stage=t.games.at(-1).stage;const round=t.games.filter(g=>g.stage===stage);
  if(t.state.finished)el('h3',t.state.round_results[stage]==='champion'?'CHAMPION':'Tournament complete',root);
  else if(round.every(g=>g.card.complete&&(stage!=='qualifying'||g.outcome))){const seed=stage==='semifinal'?select(root,[['1','Seed 1'],['2','Seed 2'],['3','Seed 3']],'2'):null;button(root,stage==='championship'?'Confirm champion':'Advance (official result)',()=>decide(stage==='championship'?'champion':'advance',seed?Number(seed.value):null));button(root,'Confirm eliminated',()=>decide('eliminated'));}
  const rank=el('input','',root);rank.type='number';rank.min=1;rank.placeholder='Official standing';rank.value=t.state.standing??'';button(root,'Save standing',()=>change('standing',{standing:rank.value===''?null:Number(rank.value)}));return;
 }
 if(t.state.finished||t.state.round_results[g.stage]){el('p','Official round closed — scores locked',root);return;}
 if(tab==='setup'){
  const opponent=el('input','',root);
  opponent.type='text';
  opponent.maxLength=100;
  opponent.placeholder='Opposing school';
  opponent.value=g.opponent||'';

  button(root,'Save opposing school',()=>change(
    'opponent',{opponent_name:opponent.value}
  ));

  const visitorFinal=el('input','',root);
  visitorFinal.type='number';
  visitorFinal.min=0;
  visitorFinal.max=300;
  visitorFinal.placeholder='Opponent manual final';
  visitorFinal.value=g.opponent_final??'';

  button(root,'Save opponent final',()=>{
    if(visitorFinal.value!=='')
      change('opponent_final',{pins:Number(visitorFinal.value)});
  },!!g.opponent_rolls.length);

  button(root,'Clear opponent final',()=>{
    if(confirm('Clear opponent final?'))
      change('opponent_final',{pins:null});
  },g.opponent_final===null);

  el('hr','',root);

  const locked=g.rolls.length>0||g.manual_final!==null||g.assignments.some(a=>a.effective_frame>1);const values=[['','Unassigned'],...t.players.map(p=>[p.id,p.name])];
  if(!locked){const fields=lineup(g,1).map((pid,i)=>{const l=el('label','Position '+(i+1)+' ',root);return select(l,values,pid);});
   fields.forEach((f,i)=>{let old=f.value;f.onfocus=()=>old=f.value;f.onchange=()=>{const other=fields.find((x,j)=>j!==i&&x.value===f.value&&f.value);if(other)other.value=old;old=f.value;};});
   button(root,'Save lineup',()=>change('lineup',{players:fields.map(f=>f.value)}));const previous=t.games[t.games.indexOf(g)-1];if(previous)button(root,'Copy previous lineup',()=>{const p=lineup(previous,10);fields.forEach((f,i)=>f.value=p[i]);});
  }else{el('p','Starting lineup locked',root);const current=lineup(g,c.current_frame||10);current.forEach((p,i)=>el('p',`${i+1}. ${name(p)}`,root));const used=g.assignments.filter(a=>a.effective_frame>1).length;el('p',`Substitutions: ${used}/2`,root);if(!c.complete&&g.rolls.length&&!c.frames.at(-1).balls.length&&used<2){const slot=select(root,current.map((p,i)=>[String(i),name(p)]),'0');const reserve=select(root,t.players.filter(p=>!current.includes(p.id)).map(p=>[p.id,p.name]),'');reserve.selectedIndex=0;button(root,'Substitute',()=>change('substitute',{slot:Number(slot.value),player_id:reserve.value}),!reserve.options.length);}}
  const final=el('input','',root);final.type='number';final.min=0;final.max=300;final.placeholder='Manual final score';final.value=g.manual_final??'';button(root,'Save manual final',()=>{if(final.value!=='')change('final',{pins:Number(final.value)});},!!g.rolls.length);button(root,'Clear manual final',()=>{if(confirm('Clear final and outcome?'))change('final',{pins:null});},g.manual_final===null);return;
 }
 const switcher=el('div','',root);
 switcher.className='t10-side-switch';

 button(switcher,t.home+' · '+c.total,()=>{
   side='home';render();
 },side==='home');

 button(switcher,(g.opponent||'Opponent')+' · '+g.opponent_card.total,()=>{
   side='away';render();
 },side==='away');

 if(side==='away'){
   renderOpponent(g);
   return;
 }

 el('h2',`${c.total} — ${c.complete?'Game complete':'Frame '+c.current_frame}`,root);
 const frames=el('div','',root);frames.className='t10-frames';for(let i=1;i<=10;i++){const f=c.frames.find(f=>f.frame===i);const cell=el('div','',frames);el('small',i,cell);el('strong',marks(f?.balls||[]),cell);el('span',f?.cumulative??(f?.complete?'…':''),cell);if(f?.balls.length&&g.manual_final===null)button(cell,'Edit',()=>{const v=prompt('Enter pins separated by commas (e.g. 10 or 7,3)',f.balls.join(','));if(v!==null&&/^\s*\d+(\s*,\s*\d+){0,2}\s*$/.test(v))change('frame',{frame:i,balls:v.split(',').map(Number)});});}
 if(!c.complete){const l=lineup(g,c.current_frame),ready=l.every(Boolean);el('p',`Bowler: ${name(l[(c.current_frame-1)%5])}`,root);if(!ready)button(root,'Set starting lineup',()=>{tab='setup';render();});const pad=el('div','',root);pad.className='t10-pad';for(let n=0;n<=10;n++)button(pad,n===10?'10 / X':String(n),()=>change('roll',{pins:n}),!ready||n>c.available_pins);}
 button(root,'Undo last ball',()=>{if(!g.outcome||confirm('Undo and clear recorded outcome?'))change('undo');},!g.rolls.length);
 if(c.complete){el('h3','Record outcome',root);const outcomes=el('div','',root);outcomes.className='t10-nav';for(const [v,l] of (g.stage==='qualifying'?[['win','WIN +'+t.win_bonus],['tie','TIE +'+t.tie_bonus],['loss','LOSS +0']]:[]))button(outcomes,l+(g.outcome===v?' ✓':''),()=>change('outcome',{outcome:v}),g.outcome===v||g.opponent_card.complete);const next=t.games[t.games.indexOf(g)+1];if(next)button(root,'Next game',()=>change('active',{game_id:next.id}),g.stage==='qualifying'&&!g.outcome);if(!next)button(root,'Round results',()=>{tab='summary';render();});}
}
load().catch(e=>$('status').textContent=e.message);
})();
