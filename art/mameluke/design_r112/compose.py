from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
import json,hashlib,html
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r112');root=O/'review';root.mkdir(exist_ok=True)
def sha(p):
    with Path(p).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',17)
small=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',14)
rows=[]
for style in ['scale','lamellar']:
    p=H/(style+'_selected_render_receipt.json')
    if not p.exists():p=H/(style+'_render_receipt.json')
    rows+=json.loads(p.read_text())['images']
assert len(rows)==720 and all(sha(r['path'])==r['sha256'] for r in rows)
def picture(path,size):
    im=Image.open(path).convert('RGBA');bg=Image.new('RGBA',im.size,(28,33,41,255));bg.alpha_composite(im);return bg.convert('RGB').resize(size,Image.Resampling.LANCZOS)
entries=[];sheets=[]
for ident in sorted({r['id'] for r in rows}):
    source=[r for r in rows if r['id']==ident];first=source[0];entry={k:first[k] for k in ['id','style','mode','weapon']};entry['views']={};entry['proofs']=[]
    label=first['style'].title()+' / '+first['mode'].title()+' / '+first['weapon'].title()
    for view in ['quarter','game']:
        frames=sorted([r for r in source if r['view']==view and r['kind']=='loop'],key=lambda r:r['source_index']);assert [r['source_index'] for r in frames]==list(range(0,120,3))
        panels=[];sheet=Image.new('RGB',(224*8,250*5),(20,24,31));sd=ImageDraw.Draw(sheet)
        for j,r in enumerate(frames):
            panel=Image.new('RGB',(448,480),(28,33,41));panel.paste(picture(r['path'],(448,448)),(0,28));draw=ImageDraw.Draw(panel);draw.text((12,4),label+' | '+view,font=font,fill='white');draw.text((12,457),f'{r["time_seconds"]:.1f}s / 4.0s',font=small,fill=(200,206,216));panels.append(panel)
            tile=picture(r['path'],(224,224));x=(j%8)*224;y=(j//8)*250;sheet.paste(tile,(x,y));sd.text((x+5,y+226),f'{j:02}  {r["time_seconds"]:.1f}s',font=small,fill='white')
        path=root/(ident+'_'+view+'.gif');panels[0].save(path,save_all=True,append_images=panels[1:],duration=100,loop=0,optimize=False,disposal=2)
        decoded=[];duration=0
        with Image.open(path) as gif:
            assert gif.n_frames==40
            for j in range(gif.n_frames):gif.seek(j);duration+=gif.info['duration'];decoded.append(sha(frames[j]['path']))
        assert duration==4000
        timeline=root/(ident+'_'+view+'_timeline.jpg');sheet.save(timeline,quality=94);sheets.append(str(timeline))
        entry['views'][view]={'file':path.name,'sha256':sha(path),'frames':40,'duration_ms':4000,'timeline':timeline.name,'source_png_sha256':decoded}
    proof=[r for r in source if r['kind']=='proof'];assert len(proof)==10
    sheet=Image.new('RGB',(320*5,352*2),(20,24,31));draw=ImageDraw.Draw(sheet)
    for j,r in enumerate(proof):
        name=ident+'_'+r['view']+'_'+str(r['source_index']).zfill(3)+'.jpg';file=root/name;picture(r['path'],(640,640)).save(file,quality=95)
        entry['proofs'].append({'file':name,'view':r['view'],'source_index':r['source_index'],'sha256':sha(file)})
        x=(j%5)*320;y=(j//5)*352;sheet.paste(picture(r['path'],(320,320)),(x,y));draw.text((x+6,y+325),r['view']+' / '+str(round(r['time_seconds'],2))+'s',font=font,fill='white')
    sheetfile=root/(ident+'_proofs.jpg');sheet.save(sheetfile,quality=94);sheets.append(str(sheetfile));entry['proof_sheet']=sheetfile.name;entries.append(entry)
page='''<!doctype html><html><head><meta charset="utf-8"><title>Mameluke — forward bow review</title><style>
body{background:#141820;color:#e6e9ed;font:16px system-ui;margin:0}main{max-width:1400px;margin:auto;padding:26px}h1{font-size:28px;margin-bottom:8px}p{color:#bdc6d3;line-height:1.5;max-width:1000px}button,select{background:#2b3341;color:white;border:1px solid #657085;border-radius:5px;padding:9px;margin:5px 9px 5px 0}button.on{background:#805824}.toolbar{position:sticky;top:0;background:#141820f5;padding:10px 0;z-index:1}.grid{display:grid;grid-template-columns:repeat(2,minmax(300px,1fr));gap:20px}.card{background:#202630;border-radius:10px;padding:15px}.card img.main{width:100%;max-height:600px;object-fit:contain}.card h2{font-size:20px}.links a{display:inline-block;margin:6px 10px 6px 0;color:#cbdcf8}a{color:#cfddf3}.note{border-left:3px solid #8b9db8;padding-left:14px}#detail{display:none}#detail img{width:100%}@media(max-width:800px){.grid{grid-template-columns:1fr}}
</style></head><body><main><h1>Mameluke · complete forward bow shots</h1><p>Current scale-mail and lamellar outfits, standing and riding. The saber stays sheathed; only lance loadouts carry the diagonal lance beneath the shield. Each loop includes the complete four-second shot and recovery, at its original speed.</p><p class="note">This is the first current-outfit bow review: forward aim only. The other seven relative aims, independent horse/shot clocks, exported layers and in-game behavior remain separate checks. Preview sampling is 10fps; the original source action is 30fps. Native setup files use the accompanying replay recipe and cache; they are not baked game animation banks.</p><div class="toolbar">Armor <select id="armor"><option value="scale">Scale mail</option><option value="lamellar">Lamellar</option></select>Movement <select id="mode"><option value="stationary">Standing</option><option value="riding">Riding</option></select>View <select id="view"><option value="quarter">Close three-quarter</option><option value="game">Game camera</option></select></div><div id="grid" class="grid"></div><div id="detail"></div><p>Native Cycles renders using the existing sprite lighting. Original source files and approved idles, riding and melee are preserved. No game installation.</p></main><script>
const data=ENTRIES;function show(){const armor=document.querySelector('#armor').value,mode=document.querySelector('#mode').value,view=document.querySelector('#view').value;document.querySelector('#grid').innerHTML=data.filter(e=>e.style===armor&&e.mode===mode).map(e=>`<article class="card"><h2>${e.weapon==='lance'?'Lance loadout':'Saber loadout'}</h2><img class="main" src="${e.views[view].file}"><div class="links"><a target="_blank" href="${e.views[view].timeline}">Complete timeline</a><a target="_blank" href="${e.proof_sheet}">Angles and hands</a></div><div class="links">${e.proofs.map(p=>`<a target="_blank" href="${p.file}">${p.view} ${+(p.source_index/30).toFixed(2)}s</a>`).join('')}</div></article>`).join('')}document.querySelectorAll('select').forEach(e=>e.addEventListener('change',show));show();</script></body></html>'''.replace('ENTRIES',json.dumps(entries))
(root/'index.html').write_text(page,encoding='utf-8')
receipt={'review':str(root/'index.html'),'entries':entries,'complete_forward_combinations':8,'unique_loop_PNGs':640,'static_proofs':80,'GIFs':16,'source_duration_seconds':4,'preview_fps':10,'author_review':'pending','installed':False,'self_review_sheets':sheets}
(H/'media_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'review':receipt['review'],'loops':16,'proofs':80,'sheets':len(sheets)}))
