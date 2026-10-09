"""Nine compact appearance overlays, with a full updated default atlas for fallback."""
import argparse,csv,json,hashlib,shutil
from pathlib import Path
import numpy as np
from PIL import Image
H=Path(__file__).resolve().parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest().upper()
read=lambda p:json.loads(Path(p).read_text(encoding='utf-8-sig'))
ap=argparse.ArgumentParser();ap.add_argument('--plan',type=Path,required=True);a=ap.parse_args();plan=read(a.plan);O=Path(plan['output']);base=O/'baseline/Vanguard/body_skirmisher';M=read(base/'manifest.json')
assert sha(base/'manifest.json')==plan['baseline_atlas_sha256'].upper()
with (base/'frames.tsv').open(newline='') as f:old=list(csv.DictReader(f,delimiter='\t'))
audits=[]
for pattern in plan['patterns']:
 key=pattern['key'];out=O/'package/units/Vanguard/shields'/key/'body_skirmisher';out.mkdir(parents=True,exist_ok=False);pending=[]
 for group in plan['groups']:
  d=O/'frames'/key/group['name'];record=read(d/'frames.json');assert len(record['frames'])==len(group['samples'])*8
  for row in record['frames']:
   c0=Image.open(d/row['image']).convert('RGBA');m0=Image.open(d/row['mask']).convert('RGBA');box=c0.getchannel('A').getbbox();assert box
   c=np.array(c0.crop(box));m=np.array(m0.crop(box));assert np.array_equal(c[:,:,3],m[:,:,3]);assert row['shadow_only_pixels']>0 and row['team_on_shadow_only']==0
   phase=row['phase'];facing=row['facing'];keys=[]
   if group.get('kind')=='movement':keys=[(group['first']+(phase//2)*8+facing,phase%2)]
   else:
    keys=[(group['first']+phase*8+facing,0)]
    if group.get('kind')=='idle' and phase%2==0:
     first={'alert_javelin':984,'rest_javelin':1112,'alert_sword':1240,'rest_sword':1368}[group['name']];keys.append((first+(phase//2)*8+facing,0))
   px,py=record['camera']['pivot_px_bottom_left'];h,w=c.shape[:2]
   pending.append({'keys':keys,'c':c,'m':m,'h':h,'w':w,'px':(px-box[0])/w,'py':(py-(384-box[3]))/h})
 size=4096;page=x=y=shelf=0;placements=[];pages={}
 for f in sorted(pending,key=lambda p:-p['h']):
  if x+f['w']+2>size:x=0;y+=shelf+2;shelf=0
  if y+f['h']+2>size:page+=1;x=y=shelf=0
  placements.append((f,page,x,y));pages[page]=max(pages.get(page,0),y+f['h']+2);x+=f['w']+2;shelf=max(shelf,f['h'])
 rows=[];manifest={'schema':M['schema'],'unit':M['unit'],'file':M['file'],'pages':[],'teamColour':'R135 model-derived mask0.94, fixed paint excluded, R134 team base gain0.80','appearance':key,'sourcePlan':sha(a.plan),'pageTeamMaskStrengths':[.94]*len(pages)}
 for page,height in pages.items():
  height=(height+3)//4*4;c=np.zeros((height,size,4),np.uint8);m=np.zeros_like(c)
  for f,n,x,y in placements:
   if n!=page:continue
   c[y:y+f['h'],x:x+f['w']]=f['c'];m[y:y+f['h'],x:x+f['w']]=f['m']
   for slot,alt in f['keys']:rows.append({'slot':str(slot),'alt':str(alt),'page':str(page),'x':str(x),'y':str(height-y-f['h']),'w':str(f['w']),'h':str(f['h']),'pivot_x':f"{f['px']:.9f}",'pivot_y':f"{f['py']:.9f}",'ppu':'64'})
  Image.fromarray(c).save(out/f'page{page}.png');Image.fromarray(m).save(out/f'page{page}_m.png')
  cc=np.array(Image.open(out/f'page{page}.png'));mm=np.array(Image.open(out/f'page{page}_m.png'))
  for f,n,x,y in placements:
   if n==page:assert np.array_equal(cc[y:y+f['h'],x:x+f['w']],f['c']) and np.array_equal(mm[y:y+f['h'],x:x+f['w']],f['m'])
  manifest['pages'].append({'name':f'page{page}.png','mask':f'page{page}_m.png','width':size,'height':height,'sha256':sha(out/f'page{page}.png'),'maskSha256':sha(out/f'page{page}_m.png')})
 assert len({(r['slot'],r['alt']) for r in rows})==len(rows)
 def table(folder,values,m):
  values.sort(key=lambda r:(int(r['slot']),int(r['alt'])))
  with (folder/'frames.tsv').open('w',newline='\n',encoding='utf-8') as f:
   w=csv.DictWriter(f,fieldnames=list(old[0]),delimiter='\t',lineterminator='\n');w.writeheader();w.writerows(values)
  m.update(frames=len(values),normal=sum(r['alt']=='0' for r in values),alternate=sum(r['alt']=='1' for r in values),framesSha256=sha(folder/'frames.tsv'))
  (folder/'manifest.json').write_text(json.dumps(m,indent=2)+'\n',encoding='utf-8')
 table(out,rows,manifest);audits.append({'pattern':key,'rendered':len(pending),'rows':len(rows),'pages':len(pages),'roundtrip':True,'manifest':sha(out/'manifest.json')})
 if key=='chevrons_white':
  full=O/'package/units/Vanguard/body_skirmisher';full.mkdir(parents=True,exist_ok=False);m=read(base/'manifest.json');offset=len(m['pages'])
  for p in m['pages']:
   for k,h in [('name','sha256'),('mask','maskSha256')]:assert sha(base/p[k])==p[h];shutil.copy2(base/p[k],full/p[k])
  for p in manifest['pages']:
   index=offset+len(m['pages'])-offset;q=dict(p);q['name']=f'page{index}.png';q['mask']=f'page{index}_m.png'
   shutil.copy2(out/p['name'],full/q['name']);shutil.copy2(out/p['mask'],full/q['mask']);m['pages'].append(q)
  keys={(r['slot'],r['alt']) for r in rows};retained=[r for r in old if (r['slot'],r['alt']) not in keys]
  updated=[{**r,'page':str(int(r['page'])+offset)} for r in rows]
  m['teamColour']=manifest['teamColour'];m['pageTeamMaskStrengths']=M['pageTeamMaskStrengths']+[.94]*len(pages);table(full,retained+updated,m)
  assert all(int(r['slot'])<768 or int(r['slot'])>887 for r in updated),'blocked digging changed'
  audits[-1]['preserved_legacy_rows']=len(retained)
 # Native menu render from approved alert, same neutral art as gameplay.
 if key=='chevrons_white':
  d=O/'frames'/key/'alert_javelin';record=read(d/'frames.json');f=next(x for x in record['frames'] if x['phase']==0 and x['facing']==3);im=Image.open(d/f['image']).convert('RGBA');im=im.crop(im.getchannel('A').getbbox())
  for rel,size in [('units/Vanguard/button.png',(96,76)),('assets/menu_vanguard.png',(44,55))]:
   p=O/'package'/rel;p.parent.mkdir(parents=True,exist_ok=True);pic=im.copy();pic.thumbnail((size[0]-2,size[1]-2),Image.Resampling.LANCZOS);canvas=Image.new('RGBA',size);canvas.alpha_composite(pic,((size[0]-pic.width)//2,size[1]-pic.height));canvas.save(p)
(O/'pack_audit.json').write_text(json.dumps(audits,indent=2)+'\n',encoding='utf-8');print('PACKED9 appearance overlays',audits,flush=True)
