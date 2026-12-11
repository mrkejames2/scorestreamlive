'use strict';
(()=>{
const $=id=>document.getElementById(id);
const el=(tag,text,parent)=>{const n=document.createElement(tag);n.textContent=text;parent.append(n);return n;};
async function api(path,options={}){const r=await fetch(path,{cache:'no-store',...options});if(!r.ok){let d;try{d=await r.json();}catch{}throw Error(typeof d?.detail==='string'?d.detail:'Request failed ('+r.status+')');}return r.json();}
const fail=e=>{$('status').textContent=e.message;};
async function init(){
 const id=location.pathname.split('/').filter(Boolean)[2];
 if(id){return;}
 const teams=await api('/api/bowling/teams');
 for(const t of teams){const o=el('option',t.name,$('team'));o.value=t.id;}
 function roster(){ $('roster').replaceChildren();const t=teams.find(t=>t.id===$('team').value);for(const p of t?.players.filter(p=>p.active)||[]){const label=el('label','',$('roster'));label.style.display='block';const c=document.createElement('input');c.type='checkbox';c.value=p.id;label.append(c,document.createTextNode(' '+p.name));}}
 $('team').onchange=roster;roster();
 const now=new Date();$('form').elements.event_date.value=[now.getFullYear(),String(now.getMonth()+1).padStart(2,'0'),String(now.getDate()).padStart(2,'0')].join('-');
 $('form').onsubmit=async e=>{e.preventDefault();const players=[...$('roster').querySelectorAll('input:checked')].map(c=>c.value);if(players.length<5||players.length>7){fail(Error('Select 5–7 bowlers'));return;}$('submit').disabled=true;try{const t=await api('/api/bowling/tournaments',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({name:e.target.elements.name.value,team_id:$('team').value,event_date:e.target.elements.event_date.value,players})});location.assign('/bowling/tournaments/'+t.id);}catch(e){fail(e);$('submit').disabled=false;}};
 for(const t of await api('/api/bowling/tournaments')){const p=el('p','',$('list'));const a=el('a',t.event_date+' — '+t.name+' — '+t.home,p);a.href='/bowling/tournaments/'+t.id;}
}
init().catch(fail);
})();
