'use strict';
(()=>{
const scene=document.getElementById('scene'), sponsor=document.getElementById('sponsor'),ad=document.getElementById('ad');
const url='/api/bowling/tournaments/public/'+encodeURIComponent(document.body.dataset.tournament);
let ads=[],adKey='',index=0,version=null;
function el(tag,value,parent,cls){const n=document.createElement(tag);if(cls)n.className=cls;n.textContent=value??'';parent.append(n);return n;}
function marks(b){return b.map((n,i)=>{if(i===1&&b[0]!==10&&b[0]+n===10)return '/';if(i===2&&b[0]===10&&b[1]!==10&&b[1]+n===10)return '/';return n===10?'X':n===0?'–':String(n);}).join(' ');}
function hide(){scene.hidden=true;sponsor.hidden=true;version=null;ads=[];adKey='';ad.removeAttribute('src');}
function rotate(){if(!ads.length){sponsor.hidden=true;return;}const a=ads[index%ads.length];ad.src=a.artwork_url;ad.alt=a.name;sponsor.hidden=false;index++;}
ad.onerror=()=>{sponsor.hidden=true;};
function metric(parent,label,value){const n=el('div','',parent,'metric');el('small',label,n);el('strong',value,n);}
function render(s){if(s.mode==='hidden'){hide();return;}const a=s.active,c=a.card,q=s.totals;scene.replaceChildren();scene.className=s.mode==='summary'?'summary':'';for(const [key,value] of [['--primary',s.branding.primary_color],['--secondary',s.branding.secondary_color]])scene.style.setProperty(key,/^#[0-9a-f]{6}$/i.test(value||'')?value:key==='--primary'?'#168344':'#18375e');
const h=el('header','',scene);if(/^\/api\/team-logos\/[A-Za-z0-9_.-]+$/.test(s.branding.logo_url||'')){const img=el('img','',h);img.src=s.branding.logo_url;img.alt='';img.onerror=()=>img.remove();}el('h1',s.name+' • '+s.home,h);el('span',s.mode==='summary'?'TOURNAMENT SUMMARY':a.stage.toUpperCase()+' • GAME '+a.number+(a.stage==='qualifying'?'/'+s.qualifying_games:''),h);
if(s.mode==='live'){const row=el('div','',scene,'frames');// B10-C-HF2: compact header and team branding.
const teamCell=el('div','',row,'team');
el('div',s.home,teamCell,'team-name');

const liveHeader=row.closest('#scene')
    ?.querySelector('header');

if(liveHeader){
    const teamLogo=liveHeader.querySelector('img');

    const bowlerHeader=document.createElement('div');
    bowlerHeader.className='hf2-bowler-header';

    if(c.complete){
        el(
            'div',
            'GAME COMPLETE',
            bowlerHeader,
            'bowler-label'
        );
    }else{
        el(
            'div',
            'NOW BOWLING',
            bowlerHeader,
            'bowler-label'
        );
        el(
            'div',
            a.current_bowler || 'Unassigned',
            bowlerHeader,
            'bowler-name'
        );
    }

    if(teamLogo){
        teamLogo.classList.add('hf2-team-logo');
        teamCell.prepend(teamLogo);
    }

    liveHeader.prepend(bowlerHeader);
}else{
    // Preserve bowler information if header is unavailable.
    if(c.complete){
        el('div','GAME COMPLETE',teamCell,'bowler-label');
    }else{
        el('div','NOW BOWLING',teamCell,'bowler-label');
        el(
            'div',
            a.current_bowler || 'Unassigned',
            teamCell,
            'bowler-name'
        );
    }
}if(c.manual_final!==null){el('div','MANUAL FINAL SCORE',row,'cell manual');}else for(let i=1;i<=10;i++){const f=c.frames.find(x=>x.frame===i);const cell=el('div','',row,'cell'+(c.current_frame===i?' current':''));el('small',i,cell);el('strong',marks(f?.balls||[]),cell);el('span',f?.cumulative??(f?.complete?'…':''),cell,f?.complete&&f.cumulative===null?'pending':'');}el('div',c.total,row,'total');

const visitor=a.opponent_card;
const awayRow=el('div','',scene,'frames opponent-row');
const awayTeam=el('div','',awayRow,'team');
el('div',a.opponent||'Opponent',awayTeam,'team-name');

if(visitor.manual_final!==null){
  el('div','MANUAL FINAL SCORE',awayRow,'cell manual');
}else{
  for(let i=1;i<=10;i++){
    const f=visitor.frames.find(x=>x.frame===i);
    const cell=el('div','',awayRow,
      'cell'+(visitor.current_frame===i?' current':''));
    el('small',i,cell);
    el('strong',marks(f?.balls||[]),cell);
    el('span',f?.cumulative??(f?.complete?'…':''),cell,
      f?.complete&&f.cumulative===null?'pending':'');
  }
}

el('div',visitor.total,awayRow,'total');

if(a.outcome)el('p',a.outcome.toUpperCase()+(a.stage==='qualifying'?' • +'+(s.games.find(g=>g.stage===a.stage&&g.number===a.number)?.bonus??0)+' BONUS PINS':''),scene);}
const m=el('div','',scene,'metrics');if(a.stage!=='qualifying'){metric(m,a.stage.toUpperCase()+' PINS',s.rounds[a.stage].pins);metric(m,'OPPONENT PINS',s.rounds[a.stage].opponent_pins);
metric(m,'ROUND GAMES',s.rounds[a.stage].completed+'/2');}if(s.finished)metric(m,'RESULT',Object.values(s.round_results).includes('champion')?'CHAMPION':'COMPLETE');metric(m,'QUALIFYING SCRATCH',q.scratch);metric(m,'BONUS','+'+q.bonus);metric(m,'QUALIFYING TOTAL',q.total);metric(m,'W–L–T',`${q.win}–${q.loss}–${q.tie}`);metric(m,'AVERAGE',q.average??'—');metric(m,'COMPLETE',q.completed+'/'+s.qualifying_games);if(s.standing!==null)metric(m,'OFFICIAL STANDING',s.standing+' / TOP '+s.qualifying_cut);if(q.pending_outcomes)metric(m,'RESULTS PENDING',q.pending_outcomes);
if(s.mode==='summary'){const grid=el('div','',scene,'games');for(const g of s.games){const n=el('div','',grid,'game');el('small',g.stage==='qualifying'?'GAME '+g.number:g.stage.toUpperCase()+' '+g.number,n);el('strong',(g.score??'—')+' / '+(g.opponent_score??'—'),n);
el('small',g.opponent||'Opponent',n);el('small',g.outcome?g.outcome.toUpperCase()+(g.bonus!==null?' · +'+g.bonus:''):'Pending',n);}}
scene.hidden=false;const next=s.sponsors.filter(a=>/^\/api\/sponsor-assets\/[A-Za-z0-9_.-]+$/.test(a.artwork_url));const key=JSON.stringify(next);if(key!==adKey){ads=next;adKey=key;index=0;rotate();}}
async function refresh(){try{const r=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(5000)});if(!r.ok)throw Error('Unavailable');const s=await r.json();if(s.mode==='hidden')hide();else if(s.version!==version){render(s);version=s.version;}else{const next=s.sponsors.filter(a=>/^\/api\/sponsor-assets\/[A-Za-z0-9_.-]+$/.test(a.artwork_url));const key=JSON.stringify(next);if(key!==adKey){ads=next;adKey=key;index=0;rotate();}}}catch{hide();}finally{setTimeout(refresh,1000);}}
setInterval(rotate,15000);refresh();
})();
