"""Match cached action boundaries; retain untouched native/proxy data separately."""
import json,hashlib,shutil,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;r=json.loads((HERE/'cloth_receipt.json').read_text());assert r['complete']
if r.get('display_join_fitting_version')==2:print('Cloth boundary fitting already recorded; preserved existing native archives.');sys.exit(0)
clips=r['clips'];sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();backup=HERE/'native_unaligned';backup.mkdir(exist_ok=True)
canon={name:np.load(clips[name]['file'])['display'][0].copy() for name in ('rest','ready','aim','walk','run','vertical','diagonal','cheer')}
for name,clip in clips.items():
 if '_to_' not in name and name not in ('inspection','vertical','diagonal','cheer'):continue
 a,b=name.split('_to_') if '_to_' in name else ('rest','rest') if name=='inspection' else (name,name)
 if name in ('vertical','diagonal','cheer'):
  # Endpoint inspection confirms these authored actions return to their exact
  # opening body/prop pose (maximum quaternion error below 0.00002 degrees).
  phases=json.loads((HERE/'endpoints.json').read_text())[name]['phases'];p0,p1=phases[0],phases[-1]
  assert np.max(np.abs(np.array(p0['prop_basis'])-np.array(p1['prop_basis'])))<1e-6
  for bone,x in p0['pose'].items():
   y=p1['pose'][bone];qa,qb=np.array(x[0]),np.array(y[0]);qa/=np.linalg.norm(qa);qb/=np.linalg.norm(qb);qd=min(np.max(np.abs(qa-qb)),np.max(np.abs(qa+qb)))
   assert max(qd,np.max(np.abs(np.array(x[1])-np.array(y[1]))))<1e-6
 path=Path(clip['file']);assert sha(path)==clip['sha256'];archive=backup/(path.stem+'_'+clip['sha256'][:12]+path.suffix)
 if not archive.exists():shutil.copy2(path,archive)
 with np.load(path) as z:data={key:z[key].copy() for key in z.files}
 raw=data['native'];display=data['display'];n=len(display);window=min(round(.35*clip['hz']),max(1,(n-1)//3));first=canon[a]-display[0];last=canon[b]-display[-1]
 for i in range(window+1):
  u=i/window;fade=1-u*u*u*(u*(u*6-15)+10);display[i]+=first*fade;display[-1-i]+=last*fade
 data['display']=display;change=float(np.linalg.norm((display-raw)*70,axis=2).max()*1000);assert change<25.,('bounded cloth join fitting',name,change)
 assert np.max(np.abs(display[0]-canon[a]))<1e-12 and np.max(np.abs(display[-1]-canon[b]))<1e-12
 np.savez_compressed(path,**data);clip['unaligned_source_sha256']=clip['sha256'];clip['sha256']=sha(path);clip['join_alignment']={'from':a,'to':b,'window_samples':window,'seconds':window/clip['hz'],'max_total_display_adjustment_mm':change,'endpoints_exact':True,'raw_proxy_and_mapped_native_unchanged':True};clip['max_display_adjustment_mm']=change
 print('ALIGNED CLOTH',name,change)
r['display_join_fitting_version']=2;r['display_join_fitting']='Quintic endpoint corrections within 0.35 seconds match the canonical cached shape at each source/target pose, including single-action recoveries whose opening/closing body+prop poses were verified equal. Native 55-vertex proxy and detailed mapped samples are unaltered and the pre-alignment banks are preserved.';(HERE/'cloth_receipt.json').write_text(json.dumps(r,indent=2))
