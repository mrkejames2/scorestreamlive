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



// B08-B: Home-driven broadcast rotation.
// This state belongs only to the browser overlay.

const B08_ROTATION_DELAY_MS = 5000;

const b08Rotation = {
    key: null,
    slot: null,
    automatic: null,
    pending: null,
    timer: null,
    latest: null,
    completed: null
};

function b08CancelTimer(){
    if(b08Rotation.timer !== null){
        clearTimeout(b08Rotation.timer);
    }

    b08Rotation.timer = null;
    b08Rotation.pending = null;
}

function b08ResetRotation(){
    b08CancelTimer();

    b08Rotation.key = null;
    b08Rotation.slot = null;
    b08Rotation.automatic = null;
    b08Rotation.latest = null;
    b08Rotation.completed = null;
}

function b08CompletedFrames(card){
    return (card.frames || []).filter(
        frame => frame.complete
    ).length;
}

function b08AllHomeComplete(s){
    return s.cards.home.every(
        card => card.complete
    );
}

function b08ResolveFeatured(s){

    const r = b08Rotation;
    const key = s.id + ':' + s.active_game;
    const automatic = s.featured_auto !== false;

    r.latest = s;

    // A newly opened game follows the current
    // authoritative featured home bowler.

    if(r.key !== key){

        b08CancelTimer();

        r.key = key;
        r.slot = s.featured;
        r.automatic = automatic;

        r.completed = b08CompletedFrames(
            s.cards.home[r.slot]
        );

        return r.slot;
    }

    // Manual selection bypasses the delay.

    if(!automatic || r.automatic !== automatic){

        b08CancelTimer();

        r.automatic = automatic;
        r.slot = s.featured;

        r.completed = b08CompletedFrames(
            s.cards.home[r.slot]
        );

        return r.slot;
    }

    const current = s.cards.home[r.slot];

    const completed = b08CompletedFrames(current);

    // If a correction reverses a frame completion,
    // cancel the pending transition.

    if(completed < r.completed){

        b08CancelTimer();

        r.completed = completed;
    }

    // All home bowlers have finished.
    // Preserve the final displayed matchup.

    if(b08AllHomeComplete(s)){

        b08CancelTimer();

        r.completed = completed;

        return r.slot;
    }

    // During an existing hold, accept updated scores
    // without restarting the five-second timer.

    if(r.timer !== null){

        r.pending = s.featured;

        return r.slot;
    }

    // No change to the featured home position.

    if(s.featured === r.slot){

        r.completed = completed;

        return r.slot;
    }

    // A completed home frame triggers the hold.

    if(completed > r.completed || current.complete){

        r.pending = s.featured;

        r.timer = setTimeout(()=>{

            r.timer = null;

            const latest = r.latest;

            if(
                !latest ||
                latest.broadcast_mode !== 'peterson_live' ||
                latest.id + ':' + latest.active_game !== r.key
            ){
                b08ResetRotation();
                return;
            }

            if(!b08AllHomeComplete(latest)){
                r.slot = latest.featured;
            }

            r.pending = null;

            r.completed = b08CompletedFrames(
                latest.cards.home[r.slot]
            );

            // Redraw from the newest received state.
            // No additional API mutation is performed.

            render(latest);

        }, B08_ROTATION_DELAY_MS);

        return r.slot;
    }

    // A non-completion change, such as a correction,
    // follows the authoritative featured position.

    r.slot = s.featured;
    r.completed = b08CompletedFrames(
        s.cards.home[r.slot]
    );

    return r.slot;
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

 // B08-B: Compact head-to-head Peterson scorecards.

 const slot = b08ResolveFeatured(s);

 document.getElementById('game-title').textContent =
     title + ' • MATCHUP ' + s.away_names[slot];

 const headings = node(
     'div','',frames,
     'score-row labels'
 );

 for(const x of [
     'BOWLER',
     ...Array.from({length:10},(_,i)=>i+1),
     'TOTAL'
 ]){
     node('div',x,headings);
 }

 for(const side of ['home','away']){

     const c = s.cards[side][slot];

     const row = node(
         'div','',frames,
         'score-row b08-matchup-row b08-'+side
     );

     const team = node('div','',row,'team');

     const bowler = side === 'home'
         ? s.home_names[slot]
         : 'Bowler '+s.away_names[slot];

     node('span',bowler,team,'b08-bowler-name');
     node('small',s[side],team,'b08-school-name');

     if(side === 'home'){

         const color = s.branding?.primary_color;

         if(/^#[0-9a-f]{6}$/i.test(color||'')){
             team.style.borderColor = color;
         }

     }

     if(c.manual_final != null){

         node(
             'div',
             'MANUAL FINAL SCORE',
             row,
             'cell b08-manual-final'
         );

     }else{

         for(let i=1;i<=10;i++){

             const f = c.frames.find(
                 x=>x.frame===i
             );

             const cell = node(
                 'div','',row,
                 'cell'+(
                     c.current_frame===i
                         ? ' current'
                         : ''
                 )
             );

             node(
                 'div',
                 marks(f?.balls||[],i),
                 cell,
                 'marks'
             );

             node(
                 'div',
                 f?.cumulative??'',
                 cell,
                 'cumulative'
             );

             if(
                 side==='home' &&
                 slot===s.featured &&
                 f?.balls?.length &&
                 s.frame_names?.[i-1] &&
                 s.frame_names[i-1]!==bowler
             ){
                 node(
                     'small',
                     s.frame_names[i-1],
                     cell,
                     'b08-substitute'
                 );
             }
         }
     }

     node('div',c.total,row,'total');
 }

 node(
     'div',
     `${s.home} ${s.totals.home}  •  `+
     `${title}  •  ${s.away} ${s.totals.away}`,
     frames,
     'p-ticker'
 );

 const ads=(s.sponsors||[]).filter(a=>/^\/api\/sponsor-assets\/[\w.-]+$/.test(a.artwork_url));sponsor.replaceChildren();if(ads.length){const ad=ads[Math.floor(Date.now()/15000)%ads.length];const img=node('img','',sponsor);img.alt=ad.name;img.src=ad.artwork_url;img.onerror=()=>{sponsor.hidden=true};sponsor.hidden=false}panel.hidden=false;board.hidden=false;
}
