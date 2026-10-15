"""Dark native-review viewer; compositing/labels only, no art alteration."""
from pathlib import Path
import hashlib,json,math
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent
O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r111')
OUT=O/'review';assert not OUT.exists();OUT.mkdir()
BG=(35,38,44)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def picture(p):
    image=Image.open(p).convert('RGBA');bg=Image.new('RGBA',image.size,BG+(255,));bg.alpha_composite(image);return bg.convert('RGB')
entries=[]
for style in ['scale','lamellar']:
    bank=json.loads((H/(style+'_scene_receipt.json')).read_text());rows=json.loads((H/(style+'_render_receipt.json')).read_text())['images']
    for ident,p in bank['presets'].items():
        e={'id':ident,'style':style,'weapon':p['loadout'],'stroke':p['stroke'],'duration_seconds':p['duration_seconds'],'views':{},'stills':[]}
        count=(p['end']-1)//2
        for view in ['quarter','right']:
            rr=sorted([x for x in rows if x['id']==ident and x['stage']=='loop' and x['view']==view],key=lambda x:x['frame'])
            assert [x['frame'] for x in rr]==list(range(1,p['end'],2));images=[]
            for row in rr:
                assert sha(row['path'])==row['sha256'];im=picture(row['path']);ImageDraw.Draw(im).text((8,8),f"{(row['frame']-1)/40:.3f}s / {p['duration_seconds']:.2f}s",fill='#eee');images.append(im)
            name=ident+'_'+view+'.gif';images[0].save(OUT/name,save_all=True,append_images=images[1:]+images,duration=50,loop=0,optimize=False,disposal=2)
            with Image.open(OUT/name) as gif:
                assert gif.n_frames==count*2;decoded=[];duration=0
                sheet=Image.new('RGB',(8*192,math.ceil(count/8)*215),BG);draw=ImageDraw.Draw(sheet)
                for i in range(gif.n_frames):
                    gif.seek(i);duration+=gif.info['duration'];rgb=gif.convert('RGB');decoded.append(hashlib.sha256(rgb.tobytes()).hexdigest())
                    if i<count:
                        rgb.thumbnail((192,192));x=i%8*192;y=i//8*215;sheet.paste(rgb,(x,y));draw.text((x+5,y+194),f'{i/20:.3f}s',fill='#ddd')
                assert decoded[:count]==decoded[count:] and duration==round(p['duration_seconds']*2000)
            sheet.save(OUT/(ident+'_'+view+'_decoded.jpg'),quality=95)
            e['views'][view]={'file':name,'sha256':sha(OUT/name),'frames':count*2,'unique_preview_phases':count,'duration_ms':duration}
        sa=Image.open(OUT/(ident+'_quarter_decoded.jpg'));sb=Image.open(OUT/(ident+'_right_decoded.jpg'));both=Image.new('RGB',(sa.width,sa.height+sb.height),BG);both.paste(sa,(0,0));both.paste(sb,(0,sa.height));both.save(OUT/(ident+'_unique_decoded.jpg'),quality=96)
        for row in [x for x in rows if x['id']==ident and x['stage']=='proof']:
            assert sha(row['path'])==row['sha256'];name=ident+'_'+row['view']+'_'+str(row['frame']).zfill(3)+'.jpg';picture(row['path']).save(OUT/name,quality=96)
            e['stills'].append({'view':row['view'],'frame':row['frame'],'file':name})
        proofs=Image.new('RGB',(3*380,3*410),BG);draw=ImageDraw.Draw(proofs)
        for i,row in enumerate(e['stills']):
            im=Image.open(OUT/row['file']);im.thumbnail((380,380));x=i%3*380;y=i//3*410;proofs.paste(im,(x,y));draw.text((x+8,y+383),row['view']+f" / {(row['frame']-1)/40:.3f}s",fill='#eee')
        proofs.save(OUT/(ident+'_proofs.jpg'),quality=96);entries.append(e)
assert len(entries)==8
page='''<!doctype html><meta charset="utf-8"><title>Mameluke — complete melee review</title><style>
body{margin:0;background:#171a1f;color:#ddd;font:16px system-ui}main{max-width:1350px;margin:auto;padding:22px}h1{font-size:25px}h2{font-size:18px;margin:6px}button{padding:10px 16px;background:#343a44;color:white;border:1px solid #788599;border-radius:5px;margin:4px;cursor:pointer}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}.card{padding:12px;background:#23262c;border-radius:8px}.loop{display:block;width:100%;max-height:650px;object-fit:contain}.note{font-size:14px;color:#b5bdc9}.stills{display:grid;grid-template-columns:repeat(3,1fr);gap:6px}.stills img{width:100%}a{color:#cfb97f}.filters{position:sticky;top:0;background:#171a1ff0;padding:9px;z-index:1}@media(max-width:700px){.grid{grid-template-columns:1fr}}</style><main>
<h1>Mameluke — saber cuts and lance thrusts</h1><p>Both current armor types. Complete preparation, attack and recovery, at the source timing.</p>
<p class="note">Native bank:40fps. Previews sample every other native phase (20fps), repeating each complete action twice. Saber down:1.50s; saber up:1.00s; each lance thrust:2.50s. Fixed full-model cameras; zoom differs to include the weapon travel. Original hands and existing source motion retained. Dark backgrounds are preview compositing only.</p>
<div class="filters"><div><button onclick="setStroke('all')">All eight</button><button onclick="setStroke('saber_downward')">Saber downward cut</button><button onclick="setStroke('saber_upward')">Saber upward cut</button><button onclick="setStroke('lance_medium')">Lance forward thrust</button><button onclick="setStroke('lance_downward')">Lance downward thrust</button></div><div><button onclick="setView('quarter')">Three-quarter</button><button onclick="setView('right')">Side</button></div></div><div class="grid" id="grid"></div>
<p class="note">3D review before export. Original attack timing and poses are retained. Wrist cuffs have been fitted, and the scale sleeve now follows the forearm correctly. Check the grip close-ups during recovery. Existing lining/underarm/waist concerns, full color/horse variants and game integration remain separately tracked.</p></main><script>
const entries=DATA;let view='quarter',stroke='all';const labels={saber_downward:'Saber · downward cut',saber_upward:'Saber · upward cut',lance_medium:'Lance · forward thrust',lance_downward:'Lance · downward thrust'};
function setStroke(s){stroke=s;paint()}function setView(v){view=v;paint()}function paint(){const grid=document.getElementById('grid');grid.replaceChildren();const order=['saber_downward','saber_upward','lance_medium','lance_downward'];for(const k of order)for(const e of entries.filter(x=>x.stroke===k&&(stroke==='all'||x.stroke===stroke))){const d=document.createElement('div');d.className='card';const h=document.createElement('h2');h.textContent=(e.style==='scale'?'Scale mail':'Lamellar')+' — '+labels[e.stroke];const im=document.createElement('img');im.className='loop';im.src=e.views[view].file;im.alt=h.textContent+' complete native action';d.append(h,im);const details=document.createElement('details'),summary=document.createElement('summary');summary.textContent='Six angles and three grip close-ups';details.append(summary);const stills=document.createElement('div');stills.className='stills';for(const row of e.stills){const link=document.createElement('a');link.href=row.file;link.target='_blank';const image=document.createElement('img');image.src=row.file;image.alt=row.view;image.title=row.view+' · '+((row.frame-1)/40).toFixed(3)+'s';link.append(image);stills.append(link)}details.append(stills);d.append(details);grid.append(d)}}paint();
</script>'''.replace('DATA',json.dumps(entries))
(OUT/'index.html').write_text(page,encoding='utf-8')
overview=Image.new('RGB',(4*300,2*330),BG);draw=ImageDraw.Draw(overview)
for i,e in enumerate(entries):
    row=next(x for x in e['stills'] if x['view']=='quarter');im=Image.open(OUT/row['file']);im.thumbnail((300,300));x=i%4*300;y=i//4*330;overview.paste(im,(x,y+25));draw.text((x+5,y+6),e['style']+' / '+e['stroke'],fill='white')
overview.save(OUT/'overview.jpg',quality=96)
for stroke in ['saber_downward','saber_upward','lance_medium','lance_downward']:
    pair=[next(e for e in entries if e['style']==style and e['stroke']==stroke) for style in ['scale','lamellar']]
    count=round(pair[0]['duration_seconds']*20);images=[]
    for i in range(count):
        canvas=Image.new('RGB',(800,440),BG);draw=ImageDraw.Draw(canvas)
        for j,e in enumerate(pair):
            im=picture(O/'frames'/e['id']/('loop_quarter_'+str(i*2+1).zfill(3)+'.png'));im.thumbnail((400,400));canvas.paste(im,(j*400,28));draw.text((j*400+8,7),e['style']+' / '+stroke,fill='white')
        draw.text((8,423),f'{i/20:.3f}s',fill='white');images.append(canvas)
    images[0].save(OUT/(stroke+'_both_armor_types.gif'),save_all=True,append_images=images[1:]+images,duration=50,loop=0,optimize=False,disposal=2)
files={p.name:sha(p) for p in OUT.iterdir() if p.is_file()}
(H/'media_receipt.json').write_text(json.dumps({'review':str(OUT/'index.html'),'entries':entries,'files':files,'presentation':'Native production renders; original source time, every second native40fps phase. Dark-background alpha compositing, labels, resize and honest cycle repetition only. No model pixel edits.','author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
print('Eight complete native melee previews:',OUT/'index.html')
