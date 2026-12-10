'use strict';
function hideSummary(){document.getElementById('bowling-summary').hidden=true}
function appendMatchPoints(s){if(s.match_points)node('div',`${s.home} ${s.match_points.points[0]} – ${s.match_points.points[1]} ${s.away} • MATCH POINTS • ${s.match_points.decided}/30 decided`,frames,'b06-points')}
function renderSummary(s){
 const root=document.getElementById('bowling-summary'), m=s.match_points,k=s.active_game, final=s.broadcast_mode==='match_summary';root.replaceChildren();
 root.style.borderColor=/^#[0-9a-f]{6}$/i.test(s.branding?.primary_color)?s.branding.primary_color:'#64748b';
 const title=final?(m.complete?'FINAL MATCH RESULTS':'MATCH IN PROGRESS'):k==='baker2'?'BAKER SERIES RESULTS':k.replace(/(\D)(\d)/,'$1 GAME $2').toUpperCase()+' RESULTS';
 node('h1',title,root);const teams=node('div','',root,'b06-row');const home=node('span',s.home,teams);if(/^\/api\/team-logos\/[\w.-]+$/.test(s.branding?.logo_url||'')){const img=node('img','',home);img.src=s.branding.logo_url;img.onerror=()=>img.remove()}node('span','PINFALL',teams);node('span',s.away,teams);
 function row(label,h,a,complete,points){const r=node('div','',root,'b06-row');node('span',h,r);node('span',label+(complete?'':' • LIVE')+(points?` (${points.join('–')} pts)`:''),r);node('span',a,r)}
 if(final){for(const c of m.categories.filter(c=>!/^peterson[12]_\d$/.test(c.key)))row(c.key.replace('_',' ').toUpperCase(),c.home,c.away,c.complete,c.points);for(const p of ['peterson1','peterson2']){const g=m.games[p];row(p.toUpperCase()+' TOTAL POINTS',g.points[0],g.points[1],g.complete)}row('TOTAL PINFALL',...m.pinfall,m.complete)}
 else if(k.startsWith('baker')){for(const p of k==='baker2'?['baker1','baker2']:['baker1']){const g=m.games[p];row(p.toUpperCase(),g.home,g.away,g.complete,g.points)}if(k==='baker2'){const c=m.categories.find(c=>c.key==='baker_combined');row('COMBINED',c.home,c.away,c.complete,c.points)}}
 else {const g=m.games[k];g.rows.forEach((r,i)=>row(`${s.summary_names[k][i]} / Visitor ${s.away_names[i]}`,r.home,r.away,r.complete,m.categories.find(c=>c.key===k+'_'+(i+1)).points));row('TEAM TOTAL',g.home,g.away,g.complete,g.points);if(k==='peterson2'){const c=m.categories.find(c=>c.key==='peterson_combined');row('COMBINED PETERSON',c.home,c.away,c.complete,c.points)}}
 node('h2',`MATCH POINTS ${m.points.join(' – ')} • ${m.decided}/30`,root);if(final&&m.complete)node('h2',m.points[0]===m.points[1]?'MATCH TIED — TIEBREAK NOT RECORDED':(m.points[0]>m.points[1]?s.home:s.away)+' WINS',root);
 const ads=(s.sponsors||[]).filter(a=>/^\/api\/sponsor-assets\/[\w.-]+$/.test(a.artwork_url));if(ads.length){const ad=ads[Math.floor(Date.now()/15000)%ads.length],img=node('img','',root,'b06-ad');img.src=ad.artwork_url;img.alt=ad.name;img.onerror=()=>img.remove()}
 root.hidden=false;
}
