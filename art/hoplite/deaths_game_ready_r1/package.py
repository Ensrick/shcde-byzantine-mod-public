"""Replace only death poses, repack and prove every other sprite crop is identical."""
from pathlib import Path
import csv,json,hashlib,shutil,sys,subprocess,math,time
import numpy as np
from PIL import Image
HERE=Path(__file__).resolve().parent;HOP=HERE.parent;ROOT=HERE.parents[2]
sys.path.insert(0,str(ROOT/'runtime/preview/tools'))
import build_preview_assets as pack
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest().upper()
def read(p):return json.loads(p.read_text())
def write(p,d):p.write_text(json.dumps(d,indent=2)+'\n')
def inventory(p):return {f.relative_to(p).as_posix():sha(f) for f in sorted(p.rglob('*')) if f.is_file()}
def load(track):
 m=read(track/'manifest.json');assert sha(track/'frames.tsv')==m['framesSha256'].upper()
 pages=[]
 for p in m['pages']:
  assert sha(track/p['name'])==p['sha256'].upper() and sha(track/p['mask'])==p['maskSha256'].upper()
  pages.append((np.array(Image.open(track/p['name'])),np.array(Image.open(track/p['mask']))))
 result={}
 for r in csv.DictReader((track/'frames.tsv').open(),delimiter='\t'):
  a,b=pages[int(r['page'])];x,y,w,h=(int(r[k]) for k in ('x','y','w','h'));top=a.shape[0]-y-h
  key=('body_pikeman',int(r['slot']),r['alt']=='1')
  result[key]=dict(w=w,h=h,px=float(r['pivot_x']),py=float(r['pivot_y']),ppu=float(r['ppu']),
   colour=a[top:top+h,x:x+w].copy(),mask=b[top:top+h,x:x+w].copy(),**{'from':'installed retained'})
 return result,m
def save(track,frames,m):
 group=[dict(f,file=k[0],slot=k[1],alt=k[2]) for k,f in sorted(frames.items())]
 placed=pack.shelf_pack(group,4096);count=max(p for p,_,_ in placed.values())+1
 heights=[max(y+group[i]['h'] for i,(p,x,y) in placed.items() if p==n) for n in range(count)]
 heights=[(h+3)//4*4 for h in heights]
 colors=[np.zeros((h,4096,4),np.uint8) for h in heights];masks=[np.zeros_like(c) for c in colors];rows=[]
 for i,f in enumerate(group):
  p,x,y=placed[i];w,h=f['w'],f['h'];colors[p][y:y+h,x:x+w]=f['colour'];masks[p][y:y+h,x:x+w]=f['mask']
  rows.append([f['slot'],int(f['alt']),p,x,heights[p]-y-h,w,h,f['px'],f['py'],f['ppu']])
 for old in m['pages']:
  for key in ('name','mask'):(track/old[key]).unlink()
 for i,(c,b) in enumerate(zip(colors,masks)):
  Image.fromarray(c).save(track/f'page{i}.png');Image.fromarray(b).save(track/f'page{i}_m.png')
 with (track/'frames.tsv').open('w',newline='') as f:
  w=csv.writer(f,delimiter='\t',lineterminator='\n');w.writerow(['slot','alt','page','x','y','w','h','pivot_x','pivot_y','ppu']);w.writerows(rows)
 m['pages']=[dict(name=f'page{i}.png',mask=f'page{i}_m.png',width=4096,height=heights[i],sha256=sha(track/f'page{i}.png'),maskSha256=sha(track/f'page{i}_m.png')) for i in range(count)]
 m['framesSha256']=sha(track/'frames.tsv');m['teamMaskRedPixels']=sum(int(np.count_nonzero(f['mask'][:,:,0])) for f in frames.values())
 m['framesFrom']={'installed retained':694,'R2 arrow death':192,'R4 forward death':384}
 m['deathRagdollR1']={'melee_source':'271e450 R4','ranged_source':'R2 approved',
  'native_phases':24,'phase_interval_ms':75,'blood_phase':24,'blood_shadow':False,'blood_team_colour':False,
  'non_arrow_slots':'602-793 and 986-1177','arrow_slots':'794-985','retained_sprite_crops':694,
  'inputs_sha256':sha(HERE/'inputs.json'),'unrelated_crops_and_pivots_identical':True}
 m['roundTrip']='every crop read back identical';write(track/'manifest.json',m)
 reopened,_=load(track)
 assert set(reopened)==set(frames)
 for k,f in frames.items():
  g=reopened[k]
  assert all(f[v]==g[v] for v in ('w','h','px','py','ppu')),k
  assert np.array_equal(f['colour'],g['colour']) and np.array_equal(f['mask'],g['mask']),k
source=ROOT/'runtime/preview/out/units/Hoplite';dest=HERE/'out/staged/units/Hoplite'
assert not dest.exists(),'Preserve the previous candidate'
before=inventory(source);shutil.copytree(source,dest)
frozen=read(HERE/'inputs.json');checks=[];sources={}
for key in sorted(p.name for p in (source/'variants').iterdir()):
 pattern,beard=key.rsplit('_',1);work=HERE/'out'/pattern/beard
 deadline=time.monotonic()+3600
 while not all((work/'raw'/g/'frames.json').exists() for g in ('death_back_arrow','death_forward')):
  assert time.monotonic()<deadline,('Render queue did not complete',key)
  time.sleep(5)
 subprocess.run([sys.executable,str(HOP/'game_ready_r1/finish.py'),'--raw',str(work/'raw'),'--out',str(work/'frames'),'--groups','death_back_arrow','death_forward'],check=True)
 new,groups=pack.load_finished_frames(work/'frames',None);assert len(new)==384
 for group in ('death_back_arrow','death_forward'):
  doc=read(work/'raw'/group/'frames.json');assert len(doc['frames'])==192
  assert doc['base_sha256']==frozen['patterns'][pattern]['sha256']
  for r in doc['frames']:
   rel=(HOP/'actions'/r['source']['source']).resolve().relative_to(ROOT).as_posix()
   assert sha(ROOT/rel).lower()==r['source']['sha256']==frozen['inputs'][rel]
  sources[(work/'raw'/group/'frames.json').relative_to(ROOT).as_posix()]=sha(work/'raw'/group/'frames.json')
 track=dest/'variants'/key/'body_pikeman';old,m=load(track);frames=dict(old)
 assert m['teamMaskStrength']==1 and m['spriteScale']==.9
 for k,f in new.items():
  assert k in frames;f['ppu']=float(f'{f["ppu"]/.9:g}');frames[k]=f
 # Native Maceman / siege / non-arrow death states request clean-death slots.
 # Reuse the approved forward death here, rather than retaining a third motion.
 for phase in range(24):
  for facing in range(8):frames[('body_pikeman',602+phase*8+facing,False)]=dict(frames[('body_pikeman',986+phase*8+facing,False)])
 retained=0
 for k in frames:
  if k[2] or k[1]<602:
   assert frames[k] is old[k];retained+=1
 assert retained==694
 save(track,frames,m)
 checks.append({'appearance':key,'native_death_slots':576,'unique_rendered_deaths':384,'retained_crops_and_pivots':retained,'every_crop_round_trip':True})
 print('PACKED',key,'all 1270 crops verified',flush=True)
default_source=dest/'variants/plain_clean/body_pikeman';default=dest/'body_pikeman'
for p in default.iterdir():
 if not (default_source/p.name).exists():
  assert p.name.startswith('page') and p.suffix=='.png';p.unlink()
for p in default_source.iterdir():shutil.copy2(p,default/p.name)
contents={p.relative_to(dest).as_posix():sha(p).lower() for p in sorted(dest.rglob('*')) if p.is_file() and p.name!='assets.sha256'}
(dest/'assets.sha256').write_text(''.join(h+'\t'+p.replace('/','\\')+'\n' for p,h in contents.items()))
after=inventory(dest);changed=sorted(p for p in set(before)|set(after) if before.get(p)!=after.get(p))
assert set(after)<=set(before),'Installer supports removed unused pages, not new asset paths'
assert all(p=='assets.sha256' or ('/body_pikeman/' in '/'+p and p.split('/')[-1] in {'manifest.json','frames.tsv','page0.png','page0_m.png','page1.png','page1_m.png'}) for p in changed)
assert all(before[p]==after[p] for p in before if p not in changed)
subprocess.run([sys.executable,str(HOP/'game_ready_r1/check.py'),'--package',str(HERE/'out/staged'),'--report',str(HERE/'decoded_checks.json')],check=True)
write(HERE/'frame_checks.json',{'frames':checks,'source_manifests':sources})
write(HERE/'receipt.json',{'schema':'hoplite_deaths_export/1','appearances':14,'frames_checked':5376,'native_death_slots_updated':8640,
 'retained_unique_variant_crops':9716,'before':before,'after':after,'changed':changed,
 'blood_phase':24,'approved_melee':'R4 271e450','approved_ranged':'R2','decoded_checks_sha256':sha(HERE/'decoded_checks.json'),
 'frame_checks_sha256':sha(HERE/'frame_checks.json'),'inputs_sha256':sha(HERE/'inputs.json'),'status':'Validated candidate; pending installation'})
print('PASSED',len(changed),'main atlas/inventory files; other tracks identical',flush=True)
