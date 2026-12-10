'use strict';
function hidePeterson(){document.getElementById('peterson-team').hidden=true;document.getElementById('peterson-sponsor').hidden=true}
// B06-HF1: Independent visitor active-bowler highlight
function visitorActiveSlot(s){
    const cards = s.cards.away;

    const eligible = cards
        .map((card, slot) => ({card, slot}))
        .filter(({card, slot}) =>
            !card.complete &&
            s.overrides[slot] == null
        )
        .sort((a, b) =>
            (a.card.current_frame ?? 99) -
            (b.card.current_frame ?? 99) ||
            a.slot - b.slot
        );

    return eligible.length
        ? eligible[0].slot
        : null;
}

function renderPetersonOverlay(s){
 const visitorActive = visitorActiveSlot(s);
 const panel=document.getElementById('peterson-team'), sponsor=document.getElementById('peterson-sponsor');

 panel.dataset.position =
     s.scoreboard_position === 'right' ? 'right' : 'left';

 panel.dataset.size =
     s.scoreboard_size === 'standard' ? 'standard' : 'compact';

 sponsor.dataset.position =
     panel.dataset.position === 'right' ? 'left' : 'right';

 panel.replaceChildren();board.classList.add('peterson');frames.replaceChildren();
 const title='PETERSON GAME '+(s.active_game==='peterson1'?'1':'2');
 const h=node('header',title,panel);const color=s.branding?.primary_color;if(/^#[0-9a-f]{6}$/i.test(color))panel.style.borderColor=color;else panel.style.borderColor='';
 const table=node('div','',panel,'p-table');
 for(const side of ['home','away']){const col=node('div','',table,'p-col'),heading=node('div','',col,'p-heading');if(side==='home'&&/^\/api\/team-logos\/[\w.-]+$/.test(s.branding?.logo_url||'')){const img=node('img','',heading);img.src=s.branding.logo_url;img.onerror=()=>img.remove()}node('span',s[side],heading);
 for(let i=0;i<5;i++){const c=s.cards[side][i],r=node('div','',col,'p-row'+(((side==='home'&&i===s.featured)||(side==='away'&&i===visitorActive))?' p-featured':''));node('span',side==='home'?s.home_names[i]:'Bowler '+s.away_names[i],r);node('strong',side==='away'&&s.overrides[i]!==null?s.overrides[i]:c.total,r)}const total=node('div','',col,'p-row p-total');node('span','TOTAL',total);node('strong',s.totals[side],total)}
 const c=s.cards.home[s.featured];document.getElementById('game-title').textContent=title+' • '+s.home+' • '+(c.manual_final!=null?'MANUAL FINAL':c.complete?'FINAL':'FRAME '+c.current_frame);
 const labels=node('div','',frames,'score-row labels');for(const x of ['FEATURED BOWLER',...Array.from({length:10},(_,i)=>i+1),'TOTAL'])node('div',x,labels);
 const r=node('div','',frames,'score-row');node('div',s.home_names[s.featured],r,'team');

if(c.manual_final!=null){

    const final=node(
        'div','MANUAL FINAL SCORE',r,'cell'
    );

    final.style.gridColumn='span 10';
    final.style.display='flex';
    final.style.alignItems='center';
    final.style.justifyContent='center';
    final.style.fontWeight='bold';

}else for(let i=1;i<=10;i++){const f=c.frames.find(x=>x.frame===i),cell=node('div','',r,'cell'+(c.current_frame===i?' current':''));node('div',marks(f?.balls||[],i),cell,'marks');node('div',f?.cumulative??'',cell,'cumulative');if(s.frame_names[i-1]!==s.home_names[s.featured])node('small',s.frame_names[i-1],cell)}node('div',c.total,r,'total');node('div',`${s.home} ${s.totals.home}  •  ${title}  •  ${s.away} ${s.totals.away}`,frames,'p-ticker');
 const ads=(s.sponsors||[]).filter(a=>/^\/api\/sponsor-assets\/[\w.-]+$/.test(a.artwork_url));sponsor.replaceChildren();if(ads.length){const ad=ads[Math.floor(Date.now()/15000)%ads.length];const img=node('img','',sponsor);img.alt=ad.name;img.src=ad.artwork_url;img.onerror=()=>{sponsor.hidden=true};sponsor.hidden=false}panel.hidden=false;board.hidden=false;
}
