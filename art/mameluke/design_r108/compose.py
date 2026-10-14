from pathlib import Path
import json,hashlib,html
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r108')
OUT=O/'review';assert not OUT.exists();OUT.mkdir()
banks=json.loads((H/'banks_receipt.json').read_text())
proofs=json.loads((H/'proofs_render_receipt.json').read_text())['images']
loops=json.loads((H/'loops_gpu_render_receipt.json').read_text())['images']
BG=(35,38,44)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def opaque(path):
    im=Image.open(path).convert('RGBA');out=Image.new('RGBA',im.size,BG+(255,));out.alpha_composite(im);return out.convert('RGB')
entries=[];files={}
for bank in banks.values():
 for ident,p in bank['presets'].items():
    entry={k:p[k] for k in ['id','style','loadout','idle','duration_seconds']};entry['views']={};entry['stills']=[]
    for view in ['game','quarter']:
        rows=sorted([r for r in loops if r['preset']==ident and r['view']==view],key=lambda r:r['frame']);expected=round(p['duration_seconds']*10);assert len(rows)==expected
        assert [r['frame'] for r in rows]==list(range(1,p['end'],4)),('Missing/duplicate/reversed native review phases',ident,view)
        frames=[]
        for row in rows:
            assert sha(row['path'])==row['sha256'];im=opaque(row['path']);ImageDraw.Draw(im).text((6,6),str(round(row['seconds'],1))+'s',fill=(210,213,220));frames.append(im)
        ms=100
        name=ident+'_'+view+'.gif';frames[0].save(OUT/name,save_all=True,append_images=frames[1:],duration=ms,loop=0,optimize=False,disposal=2)
        with Image.open(OUT/name) as gif:
            assert gif.n_frames==expected
            duration=0;sheet=Image.new('RGB',(12*112,((expected+11)//12)*128),BG);draw=ImageDraw.Draw(sheet)
            for i in range(gif.n_frames):
                gif.seek(i);duration+=gif.info['duration'];frame=gif.convert('RGB');frame.thumbnail((112,112));x=(i%12)*112;y=(i//12)*128;sheet.paste(frame,(x,y));draw.text((x+3,y+113),str(i)+' / '+str(round(i*ms/1000,2))+'s',fill=(225,225,225))
            assert duration==round(p['duration_seconds']*1000)
        sheet.save(OUT/(ident+'_'+view+'_decoded.jpg'),quality=92)
        entry['views'][view]={'file':name,'frames':expected,'duration_ms':duration,'sha256':sha(OUT/name)}
    game=Image.open(OUT/(ident+'_game_decoded.jpg'));quarter=Image.open(OUT/(ident+'_quarter_decoded.jpg'))
    pair=Image.new('RGB',(game.width,game.height+quarter.height),BG);pair.paste(game,(0,0));pair.paste(quarter,(0,game.height));pair.save(OUT/(ident+'_all_decoded.jpg'),quality=94)
    for row in [r for r in proofs if r['preset']==ident]:
        assert sha(row['path'])==row['sha256'];name=ident+'_'+row['view']+'_'+str(row['frame'])+'.jpg';opaque(row['path']).save(OUT/name,quality=95)
        entry['stills'].append({'view':row['view'],'frame':row['frame'],'file':name})
    sheet=Image.new('RGB',(4*320,((len(entry['stills'])+3)//4)*348),BG);draw=ImageDraw.Draw(sheet)
    for i,row in enumerate(entry['stills']):
        im=Image.open(OUT/row['file']);im.thumbnail((320,320));x=(i%4)*320;y=(i//4)*348;sheet.paste(im,(x,y));draw.text((x+6,y+322),row['view']+' / frame '+str(row['frame']),fill='white')
    sheet.save(OUT/(ident+'_proofs.jpg'),quality=95)
    entries.append(entry)
overview=Image.new('RGB',(7*224,500),BG);draw=ImageDraw.Draw(overview)
for i,e in enumerate(entries):
    first=next(x for x in e['stills'] if x['view']=='quarter');im=Image.open(OUT/first['file']);im.thumbnail((224,400));overview.paste(im,(i*224,45))
    draw.text((i*224+8,8),e['style']+' / '+e['loadout'],fill='white');draw.text((i*224+8,26),e['idle'],fill='white')
overview.save(OUT/'overview.jpg',quality=95)
page='''<!doctype html><html><head><meta charset="utf-8"><title>Mameluke — idle review</title><style>
body{margin:0;background:#171a1f;color:#ddd;font:16px system-ui}main{max-width:1300px;margin:auto;padding:24px}h1{font-size:23px}button{padding:10px 15px;margin:4px;background:#30363f;border:1px solid #626b77;border-radius:5px;color:#eee;cursor:pointer}button.active{border-color:#d9bb73;color:#f5d991;background:#434135}.loops{display:grid;grid-template-columns:1fr 1fr;gap:12px}.loops img{width:100%;max-height:650px;object-fit:contain;background:#23262c}figure{margin:0}figcaption{padding:8px;color:#b9bdc6}.stills{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}.stills img{width:100%;background:#23262c}.muted{color:#a9aeb9;font-size:14px}#choices{margin-bottom:16px}@media(max-width:700px){.loops{grid-template-columns:1fr}.stills{grid-template-columns:repeat(2,1fr)}}</style></head><body><main>
<h1>Mameluke — relaxed and attentive idles</h1><p>Current fitted outfits and original hands. Full loops; the upright lance is kept fully in view.</p>
<div id="choices"></div><h2 id="name"></h2><p class="muted" id="timing"></p><div class="loops" id="loops"></div>
<h2>Other angles and grip close-up</h2><div class="stills" id="stills"></div>
<p class="muted">Native previews for author review. Existing lining/underarm fit concerns remain tracked. No sprites or game installation in this round.</p>
</main><script>const entries=DATA;
function label(e){return e.style+' · '+e.loadout+' · '+(e.idle==='look'?'looking around':e.idle)}
const choices=document.getElementById('choices');for(const e of entries){const b=document.createElement('button');b.textContent=label(e);b.id=e.id;b.onclick=()=>show(e);choices.append(b)}
function show(e){for(const b of choices.children)b.classList.toggle('active',b.id===e.id);document.getElementById('name').textContent=label(e);document.getElementById('timing').textContent=e.duration_seconds+' second complete loop. Native 40 fps; review 10 fps.';
document.getElementById('loops').replaceChildren();for(const [view,row]of Object.entries(e.views)){const f=document.createElement('figure'),im=document.createElement('img'),c=document.createElement('figcaption');im.src=row.file;im.alt=label(e)+' '+view;c.textContent=view==='game'?'Game angle':'Lower three-quarter angle';f.append(im,c);document.getElementById('loops').append(f)}
document.getElementById('stills').replaceChildren();for(const row of e.stills){const f=document.createElement('figure'),im=document.createElement('img'),c=document.createElement('figcaption');im.src=row.file;im.alt=row.view;c.textContent=row.view+' · '+((row.frame-1)/40).toFixed(2)+'s';f.append(im,c);document.getElementById('stills').append(f)}}show(entries.find(e=>e.id==='scale_saber_look')||entries[0]);</script></body></html>'''.replace('DATA',json.dumps(entries))
(OUT/'index.html').write_text(page,encoding='utf-8')
for p in sorted(OUT.iterdir()):files[p.name]=sha(p)
(H/'media_receipt.json').write_text(json.dumps({'review':str(OUT/'index.html'),'entries':entries,'files':files,'presentation':'Native rendered geometry/materials; only dark background, labels, resizing and GIF encoding. Every decoded GIF phase retained in contact sheets.','author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
print('Complete native idle review:',OUT/'index.html')
