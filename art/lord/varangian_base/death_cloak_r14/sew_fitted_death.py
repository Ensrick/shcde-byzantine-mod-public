"""Refit only the new display's left-shoulder cloak patch, not the original rig.

The original fitted mantle's left hem intersects the moving original shoulder.
Fixed rest-space30mm left allowance, tapered to zero within60mm of vertex688,
on the copied displayed mantle. Original asset and lower cape samples stay exact.
The accepted straight zipper topology is retained; full contacts remain gates.
"""
from pathlib import Path
import hashlib
base=Path(__file__).with_name('sew_death.py')
assert hashlib.sha256(base.read_bytes()).hexdigest()=='4b4ecfee9d270ba91c30e4dc938bfd605d781f83f75023e8dfd6eb7198440fd6'
code=base.read_text()
# Expand its frozen join exactly once; do not run nested mutable code adapters.
marker="exec(compile(code,str(recipe),'exec'),globals())"
assert code.count(marker)==1
insertion="""
fit_setup='''
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
left_local=chest.inverted().to_3x3()@Vector((-1,0,0));left_local.normalize()
dist=np.linalg.norm(mv-mv[688],axis=1)
fit_weights=np.clip(1-dist/.060,0,1)**2
fit_allowance=.030
def fit_mantle(v):
    chest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    left=chest.to_3x3()@left_local;left.normalize()
    return v+fit_weights[:,None]*np.array(left)*fit_allowance
mv=fit_mantle(mv)
'''
assert code.count('import bpy,sys,json,hashlib,numpy as np')==1
code=code.replace('import bpy,sys,json,hashlib,numpy as np','import bpy,sys,json,hashlib,numpy as np\\nfrom mathutils import Vector')
marker2='assert len(mv)==1491 and len(cv)==1089'
assert code.count(marker2)==1;code=code.replace(marker2,marker2+'\\n'+fit_setup)
old='q=np.concatenate([m,c]);samples.append(q)'
assert code.count(old)==1;code=code.replace(old,'m=fit_mantle(m);q=np.concatenate([m,c]);samples.append(q)')
EFFECTIVE_SEAM=code
"""
code=code.replace(marker,insertion+'\n'+marker)
exec(compile(code,str(base),'exec'),globals())
(out/'effective_seam.py').write_text(EFFECTIVE_SEAM)
np.savez_compressed(out/'mantle_fit.npz',weights=fit_weights,allowance=fit_allowance,left_local=np.array(left_local),original_mantle_vertices=nc)
record.update(connector=dict(faces=65),mantle_fit=dict(centre_original_vertex=688,radius_m=.060,maximum_allowance_m=.030,affected_vertices=int((fit_weights>0).sum()),direction='Fixed left axis in original chest coordinates',sample_archive='mantle_fit.npz'),
 scope='New cloak display only: fixed tapered left-shoulder mantle allowance and original65-face seam. Archived source mantle asset/actions and raw lower-cape/body/equipment unchanged. No per-frame projection, raw cloth edits, sprites or install.')
(out/'report.json').write_text(json.dumps(record,indent=2))
print('## Fitted left-shoulder connector',candidate,record['mantle_fit'],flush=True)
