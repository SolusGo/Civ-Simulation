"""Generate a standalone, offline replay from the v4 campaign JSON."""
import argparse
import json
from pathlib import Path

HTML="""<!doctype html><html lang="en"><meta charset="utf-8"><title>Mega Simulation v4</title>
<style>body{font:15px system-ui;margin:24px;background:#16191e;color:#eaeaea}main{max-width:1200px;margin:auto}canvas{width:100%;height:auto;background:#20252c;border:1px solid #555}input{width:100%}table{width:100%;border-collapse:collapse}td,th{padding:6px;text-align:left;border-bottom:1px solid #444}button,select{background:#303740;color:white;padding:8px}#events{max-height:300px;overflow:auto}small{color:#b8bec7}</style>
<main><h1 id="heading">Mega Simulation v4</h1><p id="summary"></p><canvas id="map" width="900" height="900"></canvas>
<input id="timeline" type="range" min="0" value="0"><button id="prev">Previous</button> <button id="next">Next</button> <label>Sort <select id="sort"><option>score</option><option>science</option><option>power</option><option>tourism</option><option>votes</option><option>capitals</option></select></label>
<label> Civilization <select id="civ"><option value="">All</option></select></label><p id="detail"></p>
<h2>Standings</h2><table><thead><tr><th>Rank</th><th>Civilization</th><th>Status</th><th>Score</th><th>Cities</th><th>Capitals</th><th>Research</th><th>Military</th><th>Votes</th></tr></thead><tbody id="rows"></tbody></table>
<h2>Events up to selected turn</h2><label>Type <select id="eventfilter"><option value="">All</option></select></label><div id="events"></div><small>Strategic approximation, not native Civ V. Map shows city locations, not exact tile borders.</small></main>
<script id="data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('data').textContent), E=id=>document.getElementById(id), ctx=E('map').getContext('2d');
const frames=D.snapshots.length?D.snapshots:[D.final]; E('timeline').max=frames.length-1; E('timeline').value=frames.length-1;
const color=i=>'hsl('+((i*137.508)%360)+' 67% 62%)';
const scale=E('map').width/D.world.side;
E('heading').textContent='War of '+D.roster.length+' — Balanced Mega-Simulation v4';
E('summary').textContent=D.winner?D.winner.name+' — '+D.winner.method+' on turn '+D.endturn:'No winner by turn '+D.endturn;
function opt(select,value,label){let o=document.createElement('option');o.value=value;o.textContent=label;select.append(o)}
D.roster.forEach((c,i)=>opt(E('civ'),i,c.name));[...new Set(D.events.map(e=>e.kind))].sort().forEach(k=>opt(E('eventfilter'),k,k));
function draw(){
 const f=frames[+E('timeline').value],selected=E('civ').value,filter=E('eventfilter').value;
 ctx.clearRect(0,0,900,900);
 for(const [i,owner,x,y,p,capital,destroyed] of f.cities){
  if(destroyed)continue;ctx.globalAlpha=selected===''||+selected===owner?1:.22;
  ctx.fillStyle=color(owner);ctx.beginPath();ctx.arc(x*scale,y*scale,capital?6:3+Math.min(p,15)*.12,0,Math.PI*2);ctx.fill();
  if(capital){ctx.strokeStyle='white';ctx.stroke()}
 }ctx.globalAlpha=1;
 D.world.city_states.forEach(([x,y],j)=>{ctx.fillStyle=f.city_state_owners[j]>=0?color(f.city_state_owners[j]):'#ccc';ctx.fillRect(x*scale-2,y*scale-2,4,4)});
 E('detail').textContent='Turn '+f.turn+' | '+f.standings.filter(c=>c.alive).length+' surviving | '+f.wars.length+' wars';
 const sort=E('sort').value;const rows=f.standings.slice().sort((a,b)=>b[sort]-a[sort]||a.id-b.id);E('rows').replaceChildren();
 rows.forEach((c,i)=>{if(selected!==''&&c.id!==+selected)return;let tr=document.createElement('tr');
 [i+1,c.name,c.alive?'Alive':'Eliminated',c.score,c.cities,c.capitals,c.science,c.power,c.votes].forEach(v=>{let td=document.createElement('td');td.textContent=v;tr.append(td)});E('rows').append(tr)});
 E('events').replaceChildren();D.events.filter(e=>e.turn<=f.turn&&(!filter||e.kind===filter)&&(selected===''||e.ids.includes(+selected))).slice(-200).reverse().forEach(e=>{let p=document.createElement('p');p.textContent='T'+e.turn+' · '+e.text;E('events').append(p)});
}
for(const id of ['timeline','sort','civ','eventfilter'])E(id).addEventListener('input',draw);
E('prev').onclick=()=>{E('timeline').value=Math.max(0,+E('timeline').value-1);draw()};E('next').onclick=()=>{E('timeline').value=Math.min(frames.length-1,+E('timeline').value+1);draw()};draw();
</script>"""
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,default=Path("output/v4/campaign.json"));p.add_argument("--out",type=Path,default=Path("output/v4/replay.html"));a=p.parse_args()
    data=json.loads(a.input.read_text(encoding="utf-8"))
    # Prevent script end-tags from repository-sourced names or event text.
    payload=json.dumps(data,ensure_ascii=False).replace("<","\\u003c")
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(HTML.replace("__DATA__",payload),encoding="utf-8")
if __name__=="__main__":main()
