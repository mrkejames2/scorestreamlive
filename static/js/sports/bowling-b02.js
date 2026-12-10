'use strict';
const $=id=>document.getElementById(id);let teams=[],mid=null,state=null,busy=false,editTeam=null,editPlayer=null;
function el(tag,text,parent){const n=document.createElement(tag);if(text!==null)n.textContent=text;if(parent)parent.append(n);return n;}
function button(parent,label,fn,disabled=false){const b=el('button',label,parent);b.type='button';b.disabled=disabled;b.onclick=()=>run(fn);return b;}
async function api(path,method='GET',data){const r=await fetch('/api/bowling/'+path,{method,headers:{'Content-Type':'application/json'},body:data===undefined?undefined:JSON.stringify(data)});if(!r.ok){let d;try{d=await r.json()}catch{}throw Error(r.status+' '+JSON.stringify(d?.detail||r.statusText));}return r.json();}
async function run(fn){if(busy)return;busy=true;$('status').textContent='';try{await fn()}catch(e){$('status').textContent=e.message;if(e.message.startsWith('409')&&mid)try{await load()}catch{}}finally{busy=false}}
function options(node,items,selected){node.replaceChildren();for(const [v,t] of items){const o=el('option',t,node);o.value=v;}if(selected)node.value=selected;}
function roster(){const t=teams.find(t=>t.id===$('teams').value);$('players').replaceChildren();for(const p of t?.players||[]){const row=el('div',p.name+' — '+(p.active?(p.default_slot===null?'Substitute':'Position '+(p.default_slot+1)):'Inactive'),$('players'));button(row,'Edit',async()=>{editPlayer=p.id;const f=$('playerform');f.elements.name.value=p.name;f.elements.active.checked=p.active;f.elements.default_slot.value=p.default_slot??'';});}}
async function dashboard(){const selected=$('teams').value;teams=await api('teams');options($('teams'),teams.map(t=>[t.id,t.name]),selected);if(!$('teams').value&&teams.length)$('teams').selectedIndex=0;roster();const matches=await api('matches');options($('matches'),matches.map(m=>[m.id,m.home+' vs '+m.away]),mid);}
$('teams').onchange=()=>{editTeam=null;$('teamform').reset();updateBranding();editPlayer=null;$('playerform').reset();roster()};$('editteam').onclick=()=>{const t=teams.find(t=>t.id===$('teams').value);if(!t)return;editTeam=t.id;
const f=$('teamform');
f.reset();
f.elements.name.value=t.name??'';
f.elements.short_name.value=t.short_name??'';
f.elements.logo_url.value=t.logo_url??'';
f.elements.primary_color.value=
    t.primary_color||'#14532d';
f.elements.secondary_color.value=
    t.secondary_color||'#18375e';
updateBranding();
$('status').textContent='Editing '+t.name;
};
$('teamform').onsubmit=e=>{e.preventDefault();run(async()=>{
const d=Object.fromEntries(new FormData(e.target));

for(const key of ['primary','secondary']){
    const hex=$(key+'_hex').value.trim();
    if(!/^#[0-9a-fA-F]{6}$/.test(hex)){
        throw Error('Invalid '+key+' color');
    }
    d[key+'_color']=hex;
}

d.logo_url=d.logo_url.trim()||null;

if(d.logo_url){
    const u=new URL(d.logo_url,location.origin);
    if(!['http:','https:'].includes(u.protocol)){
        throw Error('Logo must use HTTP or HTTPS');
    }
}

const saved=await api(
    'teams'+(editTeam?'/'+editTeam:''),
    editTeam?'PUT':'POST',
    d
);

editTeam=null;
e.target.reset();
await dashboard();
$('teams').value=saved.id;
roster();
$('editteam').click();
$('status').textContent='Team branding saved successfully';
})};
$('playerform').onsubmit=e=>{e.preventDefault();run(async()=>{const d=Object.fromEntries(new FormData(e.target));d.active=e.target.elements.active.checked;d.default_slot=d.default_slot===''?null:Number(d.default_slot);await api('teams/'+$('teams').value+'/players'+(editPlayer?'/'+editPlayer:''),editPlayer?'PUT':'POST',d);editPlayer=null;e.target.reset();await dashboard()})};
$('matchform').onsubmit=e=>{e.preventDefault();run(async()=>{const d=Object.fromEntries(new FormData(e.target));d.team_id=$('teams').value;mid=(await api('setup','POST',d)).id;await dashboard();await load()})};$('resume').onclick=()=>run(async()=>{mid=$('matches').value;if(mid)await load()});$('refresh').onclick=()=>run(load);$('game').onchange=()=>{if(state){render();renderBroadcast()}};
async function load(){state=await api('setup/'+mid);$('control').hidden=false;render();renderBroadcast()}
async function change(side,action,extra={}){await api('matches/'+mid,'PATCH',{expected_version:state.version,game:$('game').value,slot:0,side,action,...extra});await load()}
function assigned(game,slot,frame){return state.assignments.filter(a=>a.kind===game&&a.slot===slot&&a.effective_frame<=frame).sort((a,b)=>b.effective_frame-a.effective_frame)[0]?.player_id}
function name(id){return state.players.find(p=>p.id===id)?.name||'Unassigned'}
// B07-A-HF4: Optional Baker manual final entry
function renderBakerManualFinal(game,side,card,s){

    const recorded =
        state.games[game].rolls[side][0].length > 0;

    const saved = s.manual_final;

    const panel = el('div',null,card);
    panel.className = 'baker-manual-hf4';

    el('strong','Manual final score',panel);

    const input = el('input',null,panel);

    input.type = 'number';
    input.min = '0';
    input.max = '300';
    input.step = '1';
    input.inputMode = 'numeric';
    input.placeholder = '0-300';
    input.value = saved ?? '';
    input.disabled = recorded;

    input.setAttribute(
        'aria-label',
        state[side]+' manual Baker final score'
    );

    button(panel,'Save Final',async()=>{

        const value = input.value.trim();

        if(!/^\d+$/.test(value)||Number(value)>300){
            throw Error('Enter a whole number from 0-300');
        }

        await api('matches/'+mid,'PATCH',{
            expected_version:state.version,
            game,
            side,
            slot:0,
            action:'baker_final',
            pins:Number(value)
        });

        await load();

        $('status').textContent =
            'Manual Baker final saved';

    },recorded);

    button(panel,'Clear Manual Final',async()=>{

        if(!confirm(
            'Clear the manual final for '+state[side]+'?'
        )) return;

        await api('matches/'+mid,'PATCH',{
            expected_version:state.version,
            game,
            side,
            slot:0,
            action:'baker_final',
            pins:null
        });

        await load();

        $('status').textContent =
            'Manual Baker final cleared';

    },saved==null);

    if(recorded){
        el('small',
            'Recorded frames exist. Live scoring is active.',
            panel);
    }else if(saved!=null){
        el('small',
            'FINAL: '+saved+' - clear to resume live scoring.',
            panel);
    }else{
        el('small',
            'Optional: enter the official final team score.',
            panel);
    }
}


// B08-A: Atomic five-position lineup editor

const b08Games = [
    'baker1', 'baker2', 'peterson1', 'peterson2'
];

const b08Labels = {
    baker1: 'Baker 1',
    baker2: 'Baker 2',
    peterson1: 'Peterson 1',
    peterson2: 'Peterson 2'
};

function b08StartingLineup(game){
    return Array.from(
        {length:5},
        (_,i)=>assigned(game,i,1)||''
    );
}

function b08LineupLocked(game){
    const g=state.games[game];

    return Object.values(g.rolls)
        .some(cards=>cards.some(r=>r.length))
        || (g.opponent||[]).some(v=>v!=null)
        || (g.home_finals||[]).some(v=>v!=null)
        || state.assignments.some(
            a=>a.kind===game&&a.effective_frame>1
        );
}

function renderB08Lineup(game){
    const root=$('lineup');
    root.replaceChildren();

    const panel=el('div',null,root);
    panel.className='b08-lineup';

    el('h3','Game lineups',panel);

    const readiness=el('div',null,panel);
    readiness.className='b08-readiness';

    for(const g of b08Games){
        const count=b08StartingLineup(g)
            .filter(Boolean).length;

        const status=el(
            'span',
            b08Labels[g]+' · '+count+'/5',
            readiness
        );

        status.dataset.ready=String(count===5);
        status.dataset.selected=String(g===game);
    }

    el('h3',b08Labels[game]+' starting lineup',panel);

    if(b08LineupLocked(game)){
        el('p',
            'Scoring or substitution history exists. '+
            'Use the existing substitution controls.',
            panel
        );
        return false;
    }

    const original=b08StartingLineup(game);
    let draft=[...original];
    const version=state.version;
    const matchId=mid;
    const rows=el('div',null,panel);
    const selects=[];

    for(let i=0;i<5;i++){
        const row=el('label',null,rows);
        row.className='b08-position';

        const title=game.startsWith('baker')
            ? 'Position '+(i+1)+' · Frames '+
                (i+1)+' & '+(i+6)
            : 'Position '+(i+1);

        el('span',title,row);

        const sel=el('select',null,row);

        options(sel,[
            ['','Unassigned'],
            ...state.players.map(p=>[p.id,p.name])
        ]);

        sel.value=draft[i];
        selects.push(sel);

        sel.onchange=()=>{
            const previous=draft[i];
            const selected=sel.value;

            const other=selected
                ? draft.findIndex(
                    (v,j)=>j!==i&&v===selected
                )
                : -1;

            if(other>=0){
                draft[other]=previous;
            }

            draft[i]=selected;
            paint();
        };
    }

    const message=el('p','',panel);
    const actions=el('div',null,panel);
    actions.className='b08-lineup-actions';

    const save=button(actions,'Save lineup',async()=>{
        if(mid!==matchId||$('game').value!==game){
            throw Error('Game changed. Reopen lineup.');
        }

        await api(
            'setup/'+matchId+'/lineup',
            'PUT',
            {
                expected_version:version,
                game,
                players:draft.map(v=>v||null)
            }
        );

        await load();

        $('status').textContent=
            b08Labels[game]+' lineup saved';
    });

    const previousIndex=b08Games.indexOf(game)-1;

    button(actions,'Copy previous lineup',async()=>{
        if(previousIndex<0)return;

        draft=b08StartingLineup(
            b08Games[previousIndex]
        );

        paint();
    },previousIndex<0);

    button(actions,'Clear lineup',async()=>{
        if(!confirm(
            'Clear the draft lineup for '+b08Labels[game]+'?'
        ))return;

        draft=Array(5).fill('');
        paint();
    });

    button(actions,'Reset unsaved changes',async()=>{
        draft=[...original];
        paint();
    });

    function paint(){
        selects.forEach(
            (sel,i)=>sel.value=draft[i]
        );

        const count=draft.filter(Boolean).length;
        const dirty=draft.some(
            (v,i)=>v!==original[i]
        );

        message.textContent=
            count+'/5 assigned'+
            (dirty?' · Unsaved changes':' · Saved');

        save.disabled=!dirty;
    }

    paint();
    return true;
}


function render(){const game=$('game').value;if(game.startsWith('peterson'))return renderPeterson(game);const home=state.scorecards[game].home[0];$('heading').textContent=state.home+' vs '+state.away;if(!renderB08Lineup(game)){el('h3','Home lineup / substitutions',$('lineup'));for(let i=0;i<5;i++){const row=el('div',`Position ${i+1} — ${name(assigned(game,i,home.current_frame||10))}`, $('lineup'));const sel=el('select',null,row);options(sel,[['','Choose bowler'],...state.players.map(p=>[p.id,p.name])]);button(row,'Assign / substitute',async()=>{if(!sel.value)return;await api('setup/'+mid+'/assignment','POST',{expected_version:state.version,game,slot:i,player_id:sel.value});await load()},home.complete)}}$('cards').replaceChildren();for(const side of ['home','away']){const s=state.scorecards[game][side][0],card=el('div',null,$('cards'));card.className='card';el('h3',(side==='home'?state.home:state.away)+' — '+s.total,card);
renderBakerManualFinal(game,side,card,s);
const frames=el('div',null,card);frames.className='frames';let idx=0;for(let f=1;f<=10;f++){const fr=s.frames.find(x=>x.frame===f),cell=el('div',null,frames);cell.className='frame'+(f===s.current_frame?' current':'');el('strong',String(f),cell);const slot=(f-1)%5;el('small',side==='home'?name(assigned(game,slot,f)):(state.visitor_labels==='alpha'?'ABCDE'[slot]:String(slot+1)),cell);el('div',fr?.balls.map((n,i)=>n===10?'X':i===1&&fr.balls[0]+n===10?'/':n===0?'-':String(n)).join(' ')||'—',cell);el('div',fr?.cumulative??'—',cell);if(fr?.balls.length)button(cell,'Edit',()=>editBowlingFrame(game,side,0,fr));}const keys=el('div',null,card);keys.className='keys';for(let n=0;n<=10;n++)button(keys,n===10?'X':String(n),()=>change(side,'roll',{pins:n}),s.complete||(side==='home'&&!assigned(game,((s.current_frame??10)-1)%5,s.current_frame??10))||n>s.available_pins);button(keys,'/',()=>change(side,'roll',{pins:s.available_pins}),s.complete||(side==='home'&&!assigned(game,((s.current_frame??10)-1)%5,s.current_frame??10))||s.available_pins===10);button(card,'Undo last roll',()=>change(side,'undo'),!state.games[game].rolls[side][0].length);}}

// B02-HF1: Branding editor

function updateBranding(){
    const f=$('teamform');
    $('primary_hex').value=f.elements.primary_color.value;
    $('secondary_hex').value=f.elements.secondary_color.value;

    const preview=$('branding-preview');
    const secondary=f.elements.secondary_color.value;
    preview.style.backgroundColor=secondary;
    preview.style.borderColor=f.elements.primary_color.value;

    const rgb=secondary.slice(1).match(/.{2}/g)
        .map(v=>parseInt(v,16)/255)
        .map(v=>v<=0.04045?v/12.92:((v+0.055)/1.055)**2.4);
    const luminance=0.2126*rgb[0]+0.7152*rgb[1]+0.0722*rgb[2];
    preview.style.color=luminance>0.179?'#000000':'#ffffff';

    $('branding-name').textContent=
        f.elements.name.value||'School name';

    $('branding-mascot').textContent=
        f.elements.short_name.value||'Team name';

    const img=$('branding-logo');
    const status=$('branding-logo-status');
    const url=f.elements.logo_url.value.trim();

    if(!url){
        img.hidden=true;
        img.removeAttribute('src');
        status.textContent='No logo selected';
        return;
    }

    try{
        const parsed=new URL(url,location.origin);
        if(!['http:','https:'].includes(parsed.protocol)){
            throw Error('Invalid logo URL');
        }

        img.onload=()=>{
            img.hidden=false;
            status.textContent='Logo preview loaded';
        };

        img.onerror=()=>{
            img.hidden=true;
            status.textContent='Unable to load logo URL';
        };

        if(img.getAttribute('src')!==parsed.href){
            img.hidden=true;
            img.src=parsed.href;
        }

    }catch{
        img.hidden=true;
        status.textContent='Invalid logo URL';
    }
}

for(const key of ['primary','secondary']){
    const picker=$('teamform').elements[key+'_color'];
    const hex=$(key+'_hex');

    picker.addEventListener('input',updateBranding);

    hex.addEventListener('input',()=>{
        if(/^#[0-9a-fA-F]{6}$/.test(hex.value)){
            picker.value=hex.value;
            updateBranding();
        }
    });
}

for(const key of ['name','short_name','logo_url']){
    $('teamform').elements[key]
        .addEventListener('change',updateBranding);
}

$('remove-logo').onclick=()=>{
    $('teamform').elements.logo_url.value='';
    updateBranding();
};

$('new-team').onclick=()=>{
    editTeam=null;
    $('teamform').reset();
    updateBranding();
    $('status').textContent='Creating new team';
};

updateBranding();


// B02-HF2: Independent bowling logo upload

$('upload-bowling-logo').onclick=()=>run(async()=>{
    if(!editTeam){
        throw Error(
            'Save the team or click Edit selected team first.'
        );
    }

    const file=$('bowling-logo-file').files[0];

    if(!file){
        throw Error('Choose a logo file first.');
    }

    const tid=editTeam;
    const data=new FormData();
    data.append('logo',file);

    const response=await fetch(
        '/api/bowling/teams/'+tid+'/logo',
        {
            method:'POST',
            body:data
        }
    );

    if(!response.ok){
        let result;
        try{
            result=await response.json();
        }catch{}

        throw Error(
            response.status+' '+
            JSON.stringify(
                result?.detail||response.statusText
            )
        );
    }

    const result=await response.json();

    const team=teams.find(t=>t.id===tid);
    if(team)team.logo_url=result.logo_url;

    if(editTeam===tid){
        $('teamform').elements.logo_url.value=
            result.logo_url;

        $('bowling-logo-file').value='';
        updateBranding();
    }

    $('status').textContent=
        'Bowling team logo uploaded and saved successfully';
});

$('remove-logo').onclick=()=>run(async()=>{
    if(!editTeam){
        $('teamform').elements.logo_url.value='';
        updateBranding();
        return;
    }

    if(!confirm('Remove the saved bowling team logo?')){
        return;
    }

    const tid=editTeam;

    await api(
        'teams/'+tid+'/logo',
        'DELETE'
    );

    const team=teams.find(t=>t.id===tid);
    if(team)team.logo_url=null;

    if(editTeam===tid){
        $('teamform').elements.logo_url.value='';
        $('bowling-logo-file').value='';
        updateBranding();
    }

    $('status').textContent='Bowling team logo removed';
});


function renderBroadcast(){
 const prefs = state.broadcast;

 $('scoreboard-position').value =
     prefs.scoreboard_position || 'left';

 $('scoreboard-size').value =
     prefs.scoreboard_size || 'compact';

 const b=state.broadcast; $('match-points').textContent=state.match_points.points.join(' – ')+' match points • '+state.match_points.decided+'/30 decided'; $('broadcast-show').disabled=false; $('broadcast-status').textContent=b.broadcast_mode!=='hidden'?'Visible: '+b.broadcast_mode+' / '+b.active_game:'Hidden'; $('featured-mode').value=b.featured_auto?'auto':String(b.featured_slot);
 $('broadcast-link').dataset.url=new URL('/bowling/overlay/'+mid,location.origin).href;
}
async function setBroadcast(mode){await api('broadcast/'+mid,'PATCH',{expected_version:state.version,active_game:mode==='hidden'?state.broadcast.active_game:$('game').value,broadcast_mode:mode});await load()}
$('broadcast-show').onclick=()=>run(()=>setBroadcast($('game').value.startsWith('peterson')?'peterson_live':'baker_live'));
$('broadcast-summary').onclick=()=>run(()=>setBroadcast($('game').value.startsWith('peterson')?'peterson_summary':'baker_summary'));
$('broadcast-final').onclick=()=>run(()=>setBroadcast('match_summary'));
$('broadcast-hide').onclick=()=>run(()=>setBroadcast('hidden'));
$('broadcast-copy').onclick=()=>run(async()=>{const url=$('broadcast-link').dataset.url;if(!url)throw Error('Open a match first');if(navigator.clipboard&&window.isSecureContext){await navigator.clipboard.writeText(url);$('status').textContent='Browser source URL copied'}else{window.prompt('Copy browser source URL',url)}});
$('featured-mode').onchange=()=>run(async()=>{const v=$('featured-mode').value;await api('setup/'+mid+'/featured','PATCH',{expected_version:state.version,slot:v==='auto'?null:Number(v)});await load()});
run(dashboard);


// B07-A-HF1: Persistent overlay layout controls

$('save-overlay-preferences').onclick = () =>
    run(async () => {

        if (!mid || !state) return;

        await api(
            'broadcast/' + mid + '/preferences',
            'PATCH',
            {
                expected_version: state.version,
                scoreboard_position:
                    $('scoreboard-position').value,
                scoreboard_size:
                    $('scoreboard-size').value
            }
        );

        await load();

        $('status').textContent =
            'Peterson scoreboard layout saved';
    });


// B07-A-HF2: Open overlay button
$('broadcast-link').onclick = () => {
    const url = $('broadcast-link').dataset.url;

    if (url) {
        window.open(url, '_blank', 'noopener');
    }
};
