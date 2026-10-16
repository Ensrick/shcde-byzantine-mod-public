from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib
H=Path(__file__).resolve().parent;O=Path(json.loads((H/'TASK.json').read_text())['output']);V=O/'review';V.mkdir(exist_ok=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',16)
def picture(path,size):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(35,40,48,255));bg.alpha_composite(im);return bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
images=[]
for style in ['scale','lamellar']:
    a=json.loads((H/(style+'_render_receipt.json')).read_text());images+=a['images']
assert len(images)==344 and all(sha(a['path'])==a['sha256'] for a in images)
entries=[];sheets=[]
for style in ['scale','lamellar']:
    for mode in ['stationary','riding']:
        subset=[a for a in images if a['style']==style and a['mode']==mode];entry={'style':style,'mode':mode,'views':{},'proofs':[]}
        for view in ['quarter','back']:
            rows=sorted([a for a in subset if a['kind']=='loop' and a['view']==view],key=lambda a:a['source_index']);assert [a['source_index'] for a in rows]==list(range(0,120,3));panels=[];sheet=Image.new('RGB',(224*8,248*5),(20,24,30));d=ImageDraw.Draw(sheet)
            for j,row in enumerate(rows):
                panel=Image.new('RGB',(448,480),(35,40,48));panel.paste(picture(row['path'],(448,448)),(0,24));pd=ImageDraw.Draw(panel);pd.text((10,3),f'{style.title()} / {mode} / {view}',font=font,fill='white');pd.text((10,458),f'{row["source_index"]/30:.1f}s / 4.0s',font=font,fill='white');panels.append(panel)
                x=j%8*224;y=j//8*248;sheet.paste(picture(row['path'],(224,224)),(x,y));d.text((x+5,y+225),f'{j:02} / {row["source_index"]/30:.1f}s',font=font,fill='white')
            name=f'{style}_{mode}_{view}';gif=V/(name+'.gif');assert not gif.exists();panels[0].save(gif,save_all=True,append_images=panels[1:],duration=100,loop=0,optimize=False,disposal=2)
            with Image.open(gif) as im:
                assert im.n_frames==40;dur=0
                for j in range(40):im.seek(j);im.convert('RGB').load();dur+=im.info['duration']
            assert dur==4000;timeline=V/(name+'_timeline.jpg');sheet.save(timeline,quality=94);sheets.append(str(timeline));entry['views'][view]={'file':gif.name,'sha256':sha(gif),'timeline':timeline.name,'frames':40,'duration_ms':dur}
        proof=[a for a in subset if a['kind']=='proof'];assert len(proof)==6;sheet=Image.new('RGB',(320*3,352*2),(20,24,30));d=ImageDraw.Draw(sheet)
        for j,row in enumerate(proof):
            name=f'{style}_{mode}_{row["view"]}_proof.jpg';file=V/name;picture(row['path'],(640,640)).save(file,quality=95);entry['proofs'].append({'view':row['view'],'file':name,'sha256':sha(file)})
            x=j%3*320;y=j//3*352;sheet.paste(picture(row['path'],(320,320)),(x,y));d.text((x+6,y+324),row['view']+' / full draw',font=font,fill='white')
        path=V/(style+'_'+mode+'_angles.jpg');sheet.save(path,quality=94);sheets.append(str(path));entry['proof_sheet']=path.name;entries.append(entry)
page='''<!doctype html><html><head><meta charset="utf-8"><title>Mameluke · Border Rider carry</title><style>body{background:#171b23;color:#e8ecf2;font:16px system-ui;margin:0}main{max-width:1350px;margin:auto;padding:25px}p{max-width:1050px;line-height:1.5;color:#c4cdd8}select{background:#303a49;color:white;border:1px solid #7c8798;padding:9px;margin:10px 15px 15px 5px}.grid{display:grid;grid-template-columns:1fr 1fr;gap:20px}article{background:#232a35;padding:15px;border-radius:8px}img{width:100%;object-fit:contain}a{color:#bcd7ff;display:inline-block;margin:7px 12px 7px 0}.note{border-left:3px solid #b79048;padding-left:14px}@media(max-width:750px){.grid{grid-template-columns:1fr}}</style></head><body><main><h1>Mameluke · current Border Rider shooting and lance carry</h1><p>The forward bow motion already matches the selected current Border Rider shot. The lance now follows that unit’s saddle-supported back-carry path, with its sling and cuffs, instead of the old rigid diagonal spine mount. The actual Mameluke lance, armor, shield, hands, horse and bow case are preserved.</p><p class="note">One relative aiming direction: forward, standing and riding, on both outfits. Complete four-second loops at original speed; previews sample 10fps from the 30fps source. Other aiming directions, independent horse/shot clocks, full support contact finishing and game export remain separate. The previously recorded outfit fit observations are retained.</p><label>Armor <select id="style"><option value="scale">Scale mail</option><option value="lamellar">Lamellar</option></select></label><label>Movement <select id="mode"><option value="stationary">Standing</option><option value="riding">Riding</option></select></label><div id="grid" class="grid"></div><div id="proofs"></div><p>Saber-only shooting has no carried lance and is unchanged from <a href="../../design_r112/review/index.html">the accepted R112 forward review</a>. No sprites or game files installed.</p></main><script>const data=ENTRIES;function show(){const e=data.find(x=>x.style===document.querySelector('#style').value&&x.mode===document.querySelector('#mode').value);document.querySelector('#grid').innerHTML=Object.entries(e.views).map(([v,x])=>`<article><h2>${v==='quarter'?'Front quarter':'Rear — lance support'}</h2><img src="${x.file}"><a target="_blank" href="${x.timeline}">Complete timeline</a></article>`).join('');document.querySelector('#proofs').innerHTML=`<p><a target="_blank" href="${e.proof_sheet}">All six angles</a>${e.proofs.map(x=>`<a target="_blank" href="${x.file}">${x.view}</a>`).join('')}</p>`}document.querySelectorAll('select').forEach(s=>s.onchange=show);show();</script></body></html>'''.replace('ENTRIES',json.dumps(entries))
(V/'index.html').write_text(page,encoding='utf8');receipt={'review':str(V/'index.html'),'entries':entries,'native_images':344,'complete_loops':8,'duration_seconds':4,'preview_fps':10,'self_review_sheets':sheets,'author_review':'pending','installed':False};(H/'media_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(receipt['review'])
