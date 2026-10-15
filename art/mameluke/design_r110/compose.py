from pathlib import Path
import json,hashlib
from PIL import Image,ImageDraw
H=Path(__file__).resolve().parent;O=Path('C:/Users/danjo/AppData/Local/CodexArt/shcde-mameluke-design/design_r110');OUT=O/'review';assert not OUT.exists();OUT.mkdir()
BG=(35,38,44)
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def picture(path):
    im=Image.open(path).convert('RGBA');background=Image.new('RGBA',im.size,BG+(255,));background.alpha_composite(im);return background.convert('RGB')
entries=[]
for style in ['scale','lamellar']:
    bank=json.loads((H/(style+'_scene_receipt.json')).read_text());rows=json.loads((H/(style+'_render_receipt.json')).read_text())['images']
    for ident,p in bank['presets'].items():
        entry={'id':ident,'style':style,'weapon':p['loadout'],'views':{},'stills':[]}
        for view in ['game','quarter']:
            rr=sorted([z for z in rows if z['id']==ident and z['stage']=='loop' and z['view']==view],key=lambda z:z['frame']);assert [z['frame'] for z in rr]==list(range(1,33))
            images=[]
            for row in rr:
                assert sha(row['path'])==row['sha256'];im=picture(row['path']);ImageDraw.Draw(im).text((7,7),f"{(row['frame']-1)/40:.3f}s",fill='#ddd');images.append(im)
            name=ident+'_'+view+'.gif';images[0].save(OUT/name,save_all=True,append_images=images[1:]+images,duration=[20,30]*32,loop=0,optimize=False,disposal=2)
            with Image.open(OUT/name) as gif:
                assert gif.n_frames==64;duration=0;sheet=Image.new('RGB',(8*160,8*180),BG);draw=ImageDraw.Draw(sheet);decoded=[]
                for i in range(gif.n_frames):
                    gif.seek(i);duration+=gif.info['duration'];image=gif.convert('RGB');decoded.append(hashlib.sha256(image.tobytes()).hexdigest());image.thumbnail((160,160));x=(i%8)*160;y=(i//8)*180;sheet.paste(image,(x,y));draw.text((x+4,y+160),f'{i%32+1} / loop {i//32+1}',fill='white')
                assert duration==1600
                assert decoded[:32]==decoded[32:],'Second complete cycle must be exactly the decoded first cycle'
            sheet.save(OUT/(ident+'_'+view+'_decoded.jpg'),quality=94)
            entry['views'][view]={'file':name,'sha256':sha(OUT/name),'frames':64,'duration_ms':1600,'unique_native_phases':32}
        a=Image.open(OUT/(ident+'_game_decoded.jpg'));b=Image.open(OUT/(ident+'_quarter_decoded.jpg'));pair=Image.new('RGB',(a.width,a.height+b.height),BG);pair.paste(a,(0,0));pair.paste(b,(0,a.height));pair.save(OUT/(ident+'_all_decoded.jpg'),quality=94)
        unique=Image.new('RGB',(a.width,1440),BG);unique.paste(a.crop((0,0,a.width,720)),(0,0));unique.paste(b.crop((0,0,b.width,720)),(0,720));unique.save(OUT/(ident+'_unique_decoded.jpg'),quality=96)
        for row in [z for z in rows if z['id']==ident and z['stage']=='proof']:
            assert sha(row['path'])==row['sha256'];name=ident+'_'+row['view']+'.jpg';picture(row['path']).save(OUT/name,quality=96);entry['stills'].append({'view':row['view'],'file':name})
        proof=Image.new('RGB',(4*320,2*345),BG);draw=ImageDraw.Draw(proof)
        for i,row in enumerate(entry['stills']):
            im=Image.open(OUT/row['file']);im.thumbnail((320,320));x=i%4*320;y=i//4*345;proof.paste(im,(x,y));draw.text((x+8,y+322),row['view'],fill='white')
        proof.save(OUT/(ident+'_proofs.jpg'),quality=96);entries.append(entry)
page='''<!doctype html><meta charset="utf-8"><title>Mameluke — full-speed riding</title><style>
body{background:#171a1f;color:#ddd;font:16px system-ui;margin:0}main{max-width:1280px;margin:auto;padding:22px}h1{font-size:25px}button{background:#343a44;color:white;padding:10px 16px;border:1px solid #7b8798;border-radius:5px;margin:5px;cursor:pointer}.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:18px}.card{background:#23262c;padding:10px;border-radius:7px}.card>img{width:100%;max-height:610px;object-fit:contain}.stills{display:grid;grid-template-columns:repeat(3,1fr);gap:5px}.stills img{width:100%}h2{font-size:18px;margin:5px}.note{color:#b5bdc9;font-size:14px}a{color:#cfb97f}@media(max-width:700px){.grid{grid-template-columns:1fr}}</style><main>
<h1>Mameluke — full-speed riding</h1><p>Both armor styles, with saber and lance. Complete original galloping gait; current fitted hands and outfits.</p><p class="note">Native 40 fps, 0.8-second gait. Every native integer phase shown; each GIF repeats the complete gait twice. Camera zooms out for the full lance; model scale is unchanged.</p><button onclick="setView('quarter')">Lower three-quarter view</button><button onclick="setView('game')">Game angle</button><div class="grid" id="grid"></div><p class="note">Native art review only; no game installation. Original covered forearm/lining and underarm concerns remain tracked. Horse coats and full finish/team-color gallery follow separately.</p></main><script>
const entries=DATA;let view='quarter';function setView(v){view=v;const grid=document.getElementById('grid');grid.replaceChildren();for(const e of entries){const d=document.createElement('div');d.className='card';const h=document.createElement('h2');h.textContent=(e.style==='scale'?'Scale mail':'Lamellar')+' · '+e.weapon;const im=document.createElement('img');im.src=e.views[view].file;im.alt=h.textContent+' complete full-speed riding loop';d.append(h,im);const details=document.createElement('details'),s=document.createElement('summary');s.textContent='Other angles and grip close-up';details.append(s);const stills=document.createElement('div');stills.className='stills';for(const row of e.stills){const a=document.createElement('a');a.href=row.file;a.target='_blank';const img=document.createElement('img');img.src=row.file;img.alt=row.view;img.title=row.view;a.append(img);stills.append(a)}details.append(stills);d.append(details);grid.append(d)}}setView(view);
</script>'''.replace('DATA',json.dumps(entries))
(OUT/'index.html').write_text(page,encoding='utf-8')
overview=Image.new('RGB',(4*320,355),BG);draw=ImageDraw.Draw(overview)
for i,e in enumerate(entries):
    im=Image.open(OUT/(e['id']+'_quarter.jpg'));im.thumbnail((320,320));overview.paste(im,(i*320,30));draw.text((i*320+8,6),e['style']+' / '+e['weapon'],fill='white')
overview.save(OUT/'overview.jpg',quality=96)
combined=[]
for phase in range(32):
    canvas=Image.new('RGB',(2*320,2*350),BG);draw=ImageDraw.Draw(canvas)
    for i,e in enumerate(entries):
        row=picture(O/'frames'/e['id']/('loop_quarter_'+str(phase+1).zfill(3)+'.png'));row.thumbnail((320,320));x=i%2*320;y=i//2*350;canvas.paste(row,(x,y+28));draw.text((x+8,y+7),e['style']+' / '+e['weapon'],fill='white')
    draw.text((7,682),f'{phase/40:.3f}s',fill='#ddd');combined.append(canvas)
combined[0].save(OUT/'all_four.gif',save_all=True,append_images=combined[1:]+combined,duration=[20,30]*32,loop=0,optimize=False,disposal=2)
with Image.open(OUT/'all_four.gif') as gif:assert gif.n_frames==64
comparison=json.loads((H/'lamellar_cuff_comparison.json').read_text());assert sha(comparison['before'])==comparison['before_sha256'] and sha(comparison['after'])==comparison['after_sha256']
sheet=Image.new('RGB',(1280,670),BG);draw=ImageDraw.Draw(sheet)
for i,key in enumerate(['before','after']):sheet.paste(picture(comparison[key]),(i*640,30));draw.text((i*640+9,9),'Original cuff at this pose' if i==0 else 'Fitted cuff — original hand/pose',fill='white')
sheet.save(OUT/'lamellar_cuff_before_after.jpg',quality=96)
page=(OUT/'index.html').read_text(encoding='utf-8');page=page.replace('</main>','<p class="note">Open fit note: small waist trim pokes through the scale-mail sash during the counter-lean. This remains tracked for a separate correction; these previews are for riding-motion review.</p><details><summary>Lamellar cuff close-up: before and after</summary><a href="lamellar_cuff_before_after.jpg" target="_blank"><img style="max-width:100%" src="lamellar_cuff_before_after.jpg" alt="Matched cuff close-ups"></a></details></main>');(OUT/'index.html').write_text(page,encoding='utf-8')
files={p.name:sha(p) for p in OUT.iterdir() if p.is_file()}
(H/'media_receipt.json').write_text(json.dumps({'review':str(OUT/'index.html'),'entries':entries,'files':files,'presentation':'Native production renders, original time; only alpha composite onto dark background, labels, resizing, GIF and review layout. No model pixel retouching.','author_review':'pending','installed':False},indent=2)+'\n',encoding='utf-8')
print('Four complete native full-speed riding previews:',OUT/'index.html')
