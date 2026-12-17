"""Write a self-contained HTML atlas from recursive_heat output."""
# === MODULE_BUILD ===
# id: english_heat_atlas
# module_kind: visualization
# public_surface: export
# === END MODULE_BUILD ===
# === CONTRACTS ===
# id: english_heat_atlas_cells
# given: one completed heat directory
# then: every frame belongs to one exact arity cell, including cold frames
# === END CONTRACTS ===
import base64
import csv
import gzip
import json
from collections import defaultdict
from pathlib import Path


def export(folder):
    folder = Path(folder)
    groups = defaultdict(lambda: defaultdict(list))
    with (folder/'frames.csv').open(encoding='utf8',newline='') as stream:
        rows = csv.reader(stream)
        next(rows)
        for key,role,n,label,*data in rows:
            groups[role][int(n)].append([int(key),label,*map(int,data[:6]),data[6]])
    with (folder/'records.csv').open(encoding='utf8',newline='') as stream:
        for i,r in enumerate(csv.DictReader(stream),1):
            groups['corpus record'][int(r['arity'])].append(
                ['R'+str(i),r['surface'],int(r['ewt']),0,0,int(r['gum']),0,0,''])
    cells = {}
    for role, group in groups.items():
        cells[role] = {}
        for n, rows in group.items():
            totals = [sum(row[i] for row in rows) for i in range(2,8)]
            raw = json.dumps(rows,ensure_ascii=False,separators=(',',':')).encode()
            cells[role][n] = [len(rows),*totals,base64.b64encode(gzip.compress(raw,5,mtime=0)).decode()]
    (folder/'English-Heat.html').write_text(PAGE.replace('/*DATA*/',json.dumps(cells)),encoding='utf8')


PAGE = r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>English · Recursive heat</title>
<style>
*{box-sizing:border-box}body{background:#0b1821;color:#f4f4ed;font:16px/1.5 system-ui;margin:auto;max-width:1120px;padding:4vw}
small,label,p{color:#acc6ca}h1{font:normal clamp(32px,6vw,58px) Georgia;margin:.1em 0}h2{font-size:19px;margin:18px 0 5px}
header{color:#58d9c0;font-weight:700;letter-spacing:2px;font-size:12px}
select,input,button{background:#182c38;border:1px solid #355261;color:inherit;font:inherit;border-radius:6px;padding:9px;max-width:100%}
label{display:inline-grid;margin:4px 10px 6px 0;font-size:13px;gap:4px}
button{cursor:pointer}button:focus-visible,.selected{outline:2px solid white;outline-offset:1px}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(40px,1fr));gap:5px;max-height:40vh;overflow:auto;padding:5px}
#grid button{font-size:13px;padding:8px 0;border:0;font-weight:bold}
#legend{height:10px;background:linear-gradient(90deg,#304554,#167e86,#77dfbe,#ffdb74);border-radius:10px;margin-top:16px}
.spread{display:flex;justify-content:space-between;flex-wrap:wrap;gap:4px}
article{padding:10px 0;border-bottom:1px solid #2a414b;overflow-wrap:anywhere}
b{white-space:pre-wrap}aside{border-top:1px solid #335461;margin-top:30px;font-size:14px}
meter{width:100%;height:10px;accent-color:#77dfbe}#info{color:#ffdb74}a{color:#77dfbe}
</style>
<header>UCHC &nbsp; / &nbsp; ENGLISH &nbsp; / &nbsp; V3</header>
<h1>Recursive heat</h1>
<p id="coverage"></p>
<label>Construction<select id="role"></select></label>
<label>Corpus<select id="corpus"><option>Combined</option><option>English Web Treebank</option><option>Written GUM</option></select></label>
<label>Measure<select id="mode"><option>Exact occurrences</option><option>Center exposure</option><option>Inherited exposure</option></select></label>
<h2>Arity</h2>
<small>Tile labels give arity. Color shows the selected total. Choose one to inspect all its frames. Centers are excluded from star arity.</small>
<div id="legend"></div><div class="spread"><small>0 · log scale</small><small id="peak"></small></div>
<div id="grid"></div><h2 id="info"></h2>
<input id="query" placeholder="Filter text or #ID" aria-label="Filter rows"> <small id="count"></small>
<section id="items"></section><button id="more">Show more</button>
<aside><p>Exact counts preserve original case and spacing. A match for a multiword spelling may overlap another match. Center exposure counts possible activations. An affix edge can match more than one operation. Inherited exposure counts paths to a child, including repeated placements. These are not sense frequencies. Local and centered views share activity. Do not sum them.</p>
<p>Open English WordNet 2025 · Princeton WordNet and Open English WordNet team.
<a href="https://universaldependencies.org/treebanks/en_ewt/">EWT</a> ·
<a href="https://universaldependencies.org/treebanks/en_gum/">GUM</a> written documents, train, dev and test.
See the accompanying archive for licenses, counts and experiment details.</p></aside>
<script>
const data=/*DATA*/;
const el=id=>document.getElementById(id), fmt=n=>n.toLocaleString('en-US');
const role=el('role'), mode=el('mode'), corpus=el('corpus'), q=el('query');
let selected,rows=[],visible=[],limit,epoch=0,maximum;
for(const k of Object.keys(data).sort())role.add(new Option(k,k));
function size(k){return Object.values(data[k]).reduce((s,x)=>s+x[0],0)}
const records=size('corpus record');
el('coverage').textContent=fmt(Object.keys(data).reduce((s,k)=>s+size(k),0)-records)+' grid frames · '+fmt(records)+' distinct corpus records';
function heat(x,i){const j=i+mode.selectedIndex;return (corpus.selectedIndex===2?0:x[j])+(corpus.selectedIndex===1?0:x[j+3])}
function palette(x){const colors=[[48,69,84],[22,126,134],[119,223,190],[255,219,116]];
let v=3*Math.log1p(x)/Math.log1p(maximum||1),i=Math.min(2,Math.floor(v));return 'rgb('+colors[i].map((a,j)=>Math.round(a+(colors[i+1][j]-a)*(v-i))).join(',')+')'}
function draw(reset){
 const cells=data[role.value],keys=Object.keys(cells);
 if(reset){mode.selectedIndex=role.value.includes('star')?1:['definition','sequence'].includes(role.value)?2:0;q.value=''}
 maximum=Math.max(...keys.map(k=>heat(cells[k],1)));
 el('peak').textContent=fmt(maximum)+' peak in view';
 if(reset || !cells[selected])selected=keys.find(k=>heat(cells[k],1)===maximum);
 el('grid').replaceChildren();
 for(const k of keys){
  const b=document.createElement('button'),n=heat(cells[k],1);
  b.style.background=palette(n);b.style.color=Math.log1p(n)>.53*Math.log1p(maximum||1)?'#06161b':'white';
  b.title=fmt(n)+' · '+fmt(cells[k][0])+' frames';b.textContent=k;b.className=k===selected?'selected':'';
  b.onclick=()=>{selected=k;q.value='';draw(false)};el('grid').append(b)
 }
 const cell=cells[selected],current=++epoch;
 el('info').textContent='Arity '+selected+' · '+fmt(cell[0])+' frames · '+fmt(heat(cell,1))+' total';
 rows=[];filter();
 const bytes=Uint8Array.from(atob(cell[7]),c=>c.charCodeAt(0));
 new Response(new Blob([bytes]).stream().pipeThrough(new DecompressionStream('gzip'))).json().then(x=>{
 if(current!==epoch)return;rows=x.sort((a,b)=>heat(b,2)-heat(a,2));filter()})
}
function filter(){const s=q.value.toLowerCase();visible=rows.filter(r=>!s||(s.startsWith('#')?'#'+String(r[0]).toLowerCase()===s:r[1].toLowerCase().includes(s)));limit=0;el('items').replaceChildren();more()}
function more(){
 for(const r of visible.slice(limit,limit+40)){
 const a=document.createElement('article'),title=document.createElement('b'),line=document.createElement('small'),m=document.createElement('meter');
 title.textContent=r[1].trim()?r[1]:JSON.stringify(r[1]);line.textContent='#'+r[0]+' · '+fmt(heat(r,2))+' selected · EWT '+fmt(r[2+mode.selectedIndex])+' · GUM '+fmt(r[5+mode.selectedIndex]);
 m.max=Math.log1p(heat(rows[0],2))||1;m.value=Math.log1p(heat(r,2));a.append(title,m,line);
 if(r[8]){let d=document.createElement('details'),s=document.createElement('summary');s.textContent='Child frame IDs';d.append(s,document.createTextNode(r[8]));a.append(d)}
 el('items').append(a)}
 limit+=40;el('count').textContent=fmt(visible.length)+' matches';el('more').hidden=visible.length<=limit
}
role.onchange=()=>draw(true);mode.onchange=corpus.onchange=()=>draw(false);el('more').onclick=more;q.oninput=filter;role.value='centered definition star';draw(true);
</script></html>"""


if __name__ == '__main__':
    import sys
    export(sys.argv[1])
