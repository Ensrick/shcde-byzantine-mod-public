"""Early native review while remaining complete loops render; never substitutes for final receipt."""
from pathlib import Path
import json
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r108')
out=O/'review_live';out.mkdir(exist_ok=True)
banks=json.loads((H/'banks_receipt.json').read_text());proofs=json.loads((H/'proofs_render_receipt.json').read_text())['images'];rows=json.loads((H/'loops_gpu_progress.json').read_text());entries=[]
parallel=H/'loops_gpu_lamellar_progress.json'
if parallel.exists():rows=[r for r in rows if r['preset'].startswith('scale_')]+json.loads(parallel.read_text())
for b in banks.values():
 for key,p in b['presets'].items():
    e={k:p[k] for k in ['id','style','loadout','idle','duration_seconds']};e['views']={};e['stills']=[]
    for view in ['game','quarter']:
        seq=sorted([x for x in rows if x['preset']==key and x['view']==view],key=lambda x:x['frame'])
        if [x['frame'] for x in seq]==list(range(1,p['end'],4)):e['views'][view]=[str(Path(x['path']).relative_to(O)).replace('\\','/') for x in seq]
    e['complete']=len(e['views'])==2
    for x in [x for x in proofs if x['preset']==key]:e['stills'].append({'view':x['view'],'frame':x['frame'],'file':str(Path(x['path']).relative_to(O)).replace('\\','/')})
    entries.append(e)
page='''<!doctype html><meta charset="utf-8"><title>Mameluke — native idle previews</title><style>body{background:#191c21;color:#ddd;font:16px system-ui;margin:24px}main{max-width:1200px;margin:auto}button{padding:9px;margin:4px;background:#353c47;color:white;border:1px solid #89909c;border-radius:4px;cursor:pointer}button.active{border-color:#e9be69;color:#f4dca5}.pair{display:grid;grid-template-columns:1fr 1fr}.pair img{width:100%;background:#23262c}.stills{display:grid;grid-template-columns:repeat(3,1fr)}.stills img{width:100%;background:#23262c}figure{margin:6px}figcaption{font-size:14px;padding:5px}#note{color:#c9b57f}</style><main><h1>Mameluke — idle previews</h1><p id="note">Early review: all static views are ready. Remaining full loops are still rendering. Reload this page after the next update.</p><div id="choices"></div><h2 id="name"></h2><p id="status"></p><button id="play">Pause / play</button><div id="loops" class="pair"></div><h2>Other angles and original grip</h2><div id="stills" class="stills"></div></main><script>const entries=DATA;let current=null,paused=false,t0=performance.now();const choices=document.getElementById('choices');
function label(e){return e.style+' · '+e.loadout+' · '+(e.idle==='look'?'looking around':e.idle)}
for(const e of entries){const b=document.createElement('button');b.id=e.id;b.textContent=label(e)+(e.complete?' ✓':' — stills ready');b.onclick=()=>show(e);choices.append(b)}
function show(e){current=e;t0=performance.now();for(const b of choices.children)b.classList.toggle('active',b.id===e.id);document.getElementById('name').textContent=label(e);document.getElementById('status').textContent=e.complete?'Complete '+e.duration_seconds+'s native loop, previewed at10fps.':'Complete loop rendering; the stills below show the current saved native.';const loops=document.getElementById('loops');loops.replaceChildren();if(e.complete)for(const [view,seq]of Object.entries(e.views)){for(const p of seq){const im=new Image;im.src='../'+p}const f=document.createElement('figure'),im=document.createElement('img'),c=document.createElement('figcaption');im.id='loop_'+view;im.src='../'+seq[0];c.textContent=view;f.append(im,c);loops.append(f)}const stills=document.getElementById('stills');stills.replaceChildren();for(const row of e.stills){const f=document.createElement('figure'),im=document.createElement('img'),c=document.createElement('figcaption');im.src='../'+row.file;c.textContent=row.view+' · '+((row.frame-1)/40).toFixed(2)+'s';f.append(im,c);stills.append(f)}}document.getElementById('play').onclick=()=>paused=!paused;let last=performance.now();function tick(t){if(paused)t0+=t-last;last=t;if(current?.complete&&!paused)for(const [view,seq]of Object.entries(current.views)){const i=Math.floor((t-t0)/100)%seq.length;const im=document.getElementById('loop_'+view);if(im.dataset.frame!==String(i)){im.src='../'+seq[i];im.dataset.frame=i}}requestAnimationFrame(tick)}show(entries[0]);requestAnimationFrame(tick);</script>'''.replace('DATA',json.dumps(entries))
if all(e['complete'] for e in entries):page=page.replace('Early review: all static views are ready. Remaining full loops are still rendering. Reload this page after the next update.','All seven complete native-frame loops are ready. Source40fps, preview10fps; pause playback to inspect a pose. Representative horse coat; final solid coats remain on the checklist.')
(out/'index.html').write_text(page,encoding='utf-8')
print('Live review ready:',out/'index.html','complete loops',sum(x['complete'] for x in entries),'of',len(entries))
