"""Native complete garment with audited rear collar and real front-clasp supports.

Retain raw frames and an early diagnostic snapshot without altering physics.
"""
from pathlib import Path
import hashlib,json,numpy as np
base=Path(__file__).with_name('native_unified.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='b2def7b804a098d91f095cd658c6f515ef34d9027c988d18293d07f2b276cc8f'
socket_path=Path('C:/CodexArtBackups/lord-varangian/death_cloak_r14/front_socket_preflight_v2.json')
sockets=json.loads(socket_path.read_text());assert sockets['pass_socket_margin'] and sockets['samples']==649 and not sockets['unsafe']
FRONT_PINS=sockets['front_pins'];assert all(len(s['indices'])>=3 for s in sockets['supports'])
code=base.read_text()
old="pins=np.flatnonzero((np.abs(v[:,0])<.1)&(np.abs(v[:,1])<.15)&(v[:,2]>1.38)).tolist()\nassert len(pins)==29 and all(i<1491 for i in pins),pins"
assert code.count(old)==1
code=code.replace(old,"assert sha(source)==sockets['source_sha256']\npins=sorted(list(range(1491,1491+33))+FRONT_PINS);assert len(pins)==33+len(FRONT_PINS)")
code=code.replace('Actual neckline29 only','Actual rear collar plus real clasp supports')
marker="group=cloth.vertex_groups.new(name='Actual rear collar plus real clasp supports');group.add(pins,1,'REPLACE')"
assert code.count(marker)==1
code=code.replace(marker,marker+"\nactual_pins={vertex.index:g.weight for vertex in cloth.data.vertices for g in vertex.groups if g.group==group.index and g.weight>0}\nassert set(actual_pins)==set(pins) and all(abs(w-1)<1e-7 for w in actual_pins.values())\nprint('## Actual collar/clasp pins',len(pins),flush=True)")
marker="out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)"
assert code.count(marker)==1;code=code.replace(marker,marker+"\n(out/'effective_recipe.py').write_text(EFFECTIVE_RECIPE)")
marker="samples.append(q)"
assert code.count(marker)==1
code=code.replace(marker,marker+"\n if f==lo:\n  checkpoint=out/'preview_120.npz';np.savez_compressed(checkpoint,positions=q)\n  (out/'preview_120.json').write_text(json.dumps(dict(frame=f,source_sha256=sha(source),raw_sha256=sha(checkpoint),socket_preflight_sha256=sha(socket_path),front_pins=FRONT_PINS,scope='Early raw native standing snapshot only; incomplete action, no quality approval')))\n  print('## Early native clasp snapshot ready',f,flush=True)")
EFFECTIVE_RECIPE=code
exec(compile(code,str(base),'exec'),globals())
report.update(actual_pin_weight_count=len(actual_pins),actual_pin_group_index=group.index,front_pins=FRONT_PINS,socket_preflight_sha256=sha(socket_path),
 effective_recipe_sha256=hashlib.sha256(EFFECTIVE_RECIPE.encode()).hexdigest(),
 scope='Connected full mantle/seam/cape native cloth, fixed fitted rest,33 rear collar and audited fixed front-clasp fabric supports. Original body/equipment/actions preserved. No raw projection/smoothing, wind/noise, sprites or install.')
(out/'report.json').write_text(json.dumps(report,indent=2))
