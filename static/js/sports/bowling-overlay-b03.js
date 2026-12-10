'use strict';
const mid=document.body.dataset.match,board=document.getElementById('board'),frames=document.getElementById('frames');
function node(tag,text,parent,cls){const n=document.createElement(tag);n.textContent=text??'';if(cls)n.className=cls;parent.append(n);return n;}
function marks(b,f){return b.map((n,i)=>{if(i===1&&b[0]!==10&&b[0]+n===10)return '/';if(f===10&&i===2&&b[0]===10&&b[1]!==10&&b[1]+n===10)return '/';return n===10?'X':n===0?'–':String(n)}).join(' ')}
function render(s){
if(s.broadcast_mode!=='peterson_live'||!s.cards){
    b08ResetRotation();
}
hidePeterson();hideSummary();if(s.broadcast_mode.endsWith("_summary")&&s.match_points){board.hidden=true;renderSummary(s);return;}if(s.broadcast_mode==='peterson_live'&&s.cards){renderPetersonOverlay(s);appendMatchPoints(s);return;}board.classList.remove('peterson');if(s.broadcast_mode!=='baker_live'||!s.cards){board.hidden=true;return;}document.getElementById('game-title').textContent='BAKER GAME '+(s.active_game==='baker1'?'1':'2')+' OF 2';frames.replaceChildren();const labels=node('div','',frames,'score-row labels');for(const x of ['TEAM',...Array.from({length:10},(_,i)=>i+1),'TOTAL'])node('div',x,labels);for(const side of ['home','away']){const c=s.cards[side],r=node('div','',frames,'score-row'),t=node('div','',r,'team');if(side==='home'){const b=s.branding||{};if(/^#[0-9a-f]{6}$/i.test(b.primary_color))t.style.borderColor=b.primary_color;if(/^#[0-9a-f]{6}$/i.test(b.secondary_color)){t.style.backgroundColor=b.secondary_color;const rgb=b.secondary_color.slice(1).match(/../g).map(x=>parseInt(x,16)/255).map(x=>x<=.04045?x/12.92:((x+.055)/1.055)**2.4);t.style.color=.2126*rgb[0]+.7152*rgb[1]+.0722*rgb[2]>.179?'#000':'#fff'}if(b.logo_url&&/^\/api\/team-logos\/[\w.-]+$/.test(b.logo_url)){const img=node('img','',t);img.alt='';img.onerror=()=>img.remove();img.src=b.logo_url;}}node('span',s[side],t);

if(c.manual_final!=null){

    const final=node(
        'div',
        'MANUAL FINAL SCORE',
        r,
        'cell'
    );

    final.style.gridColumn='span 10';
    final.style.display='flex';
    final.style.alignItems='center';
    final.style.justifyContent='center';
    final.style.fontWeight='bold';

    node('div',c.total,r,'total');
    continue;
}

for(let i=1;i<=10;i++){const f=c.frames.find(x=>x.frame===i),cell=node('div','',r,'cell'+(c.current_frame===i?' current':''));node('div',marks(f?.balls||[],i),cell,'marks');node('div',f?.cumulative??'',cell,'cumulative')}node('div',c.total,r,'total')}appendMatchPoints(s);board.hidden=false;}
let busy=false,again=false;async function refresh(){if(busy){again=true;return}busy=true;try{const r=await fetch('/api/bowling/public/'+mid,{cache:'no-store'});if(!r.ok)throw Error(r.status);render(await r.json())}catch(e){b08ResetRotation();board.hidden=true;hidePeterson();hideSummary()}finally{busy=false;if(again){again=false;refresh()}}}
if(typeof io==='function'){const socket=io();socket.on('connect',()=>{socket.emit('bowling:subscribe',{match_id:mid},()=>refresh());refresh()});socket.on('bowling:updated',d=>{if(d.match_id===mid)refresh()});}refresh();setInterval(refresh,5000);
