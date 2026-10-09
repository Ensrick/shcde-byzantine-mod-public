"""Use the actual already-audited rear collar sockets instead of a height guess.

The29 high-front mantle vertices hit the helmet during head movement. The
original33 rear cape attachment points already have a complete saved body/
equipment contact check over this action. Whole garment remains one cloth.
"""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('native_unified.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='b2def7b804a098d91f095cd658c6f515ef34d9027c988d18293d07f2b276cc8f'
code=base.read_text()
old="pins=np.flatnonzero((np.abs(v[:,0])<.1)&(np.abs(v[:,1])<.15)&(v[:,2]>1.38)).tolist()\nassert len(pins)==29 and all(i<1491 for i in pins),pins"
assert code.count(old)==1
code=code.replace(old,"pins=list(range(1491,1491+33));assert len(pins)==33")
code=code.replace('Actual neckline29 only','Actual proven rear collar33 only')
marker="group=cloth.vertex_groups.new(name='Actual proven rear collar33 only');group.add(pins,1,'REPLACE')"
assert code.count(marker)==1
verify="""
actual_pins={vertex.index:g.weight for vertex in cloth.data.vertices for g in vertex.groups if g.group==group.index and g.weight>0}
assert set(actual_pins)==set(pins) and all(abs(weight-1)<1e-7 for weight in actual_pins.values())
print('## Unified actual rear collar pins',len(actual_pins),'of',len(v),'group index',group.index,flush=True)
"""
code=code.replace(marker,marker+'\n'+verify)
marker="out=Path(sys.argv[-1]);assert not out.exists();out.mkdir(parents=True)"
assert code.count(marker)==1;code=code.replace(marker,marker+"\n(out/'effective_recipe.py').write_text(EFFECTIVE_RECIPE)")
EFFECTIVE_RECIPE=code
exec(compile(code,str(base),'exec'),globals())
report.update(actual_pin_weight_count=len(actual_pins),actual_pin_group_index=group.index,effective_recipe_sha256=hashlib.sha256(EFFECTIVE_RECIPE.encode()).hexdigest(),
 attachment='Original rear collar33 sockets from previously audited native lower cape; front mantle free to respond to helmet/body',
 scope='One connected mantle/seam/cape native cloth, fixed fitted rest, actual proven33 rear collar pins, original body/equipment/floor. Archived source assets/actions preserved; no raw projection/smoothing, sprites or install.')
(out/'report.json').write_text(json.dumps(report,indent=2))
