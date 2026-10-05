import sys,json,numpy as np,bpy
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import refit_saved_mantle_r89 as fit
old=fit.states(bpy.data.objects['BR_R89_Mantle_Native'])[0]
armor=fit.states(bpy.data.objects['BR_R89_Display_Warrior_Part_Upper'])[0]
r=json.loads((fit.OUT.parent/'mantle_neck_r60/receipt.json').read_text())
with bpy.data.libraries.load(r['candidate'],link=False) as (src,dst):
    names=[n for n in src.objects if n.startswith('Warrior_Part_Upper') and 'preserved display' in n]
    assert len(names)==1,names
    dst.objects=names+['BR_R58_Mantle | baked native cloth display']
body,cape=dst.objects
source=fit.states(body)[0];cloth=fit.states(cape)[-1]
assert source.shape==armor.shape,(source.shape,armor.shape)
ids=np.flatnonzero((np.abs(source[:,0])<.12)&(source[:,2]>1.90)&(source[:,2]<2.01))
a=source[ids];b=armor[ids];ac=a.mean(axis=0);bc=b.mean(axis=0);u,d,vt=np.linalg.svd((a-ac).T@(b-bc));rot=vt.T@u.T;t=bc-rot@ac
error=np.linalg.norm(a@rot.T+t-b,axis=1)
delta=fit.rigid(cloth,old);co=np.array([tuple(delta.inverted()@Vector(v)) for v in armor])
report=dict(chest_vertices=len(ids),fit_max_m=float(error.max()),fit_mean_m=float(error.mean()),
    direct_rotation=rot.tolist(),direct_translation=t.tolist(),
    old_cloth_delta=[list(r) for r in delta],source_body_chest=[ac.tolist(),bc.tolist()],
    source_armor_bounds=[source.min(axis=0).tolist(),source.max(axis=0).tolist()],
    old_inverse_armor_bounds=[co.min(axis=0).tolist(),co.max(axis=0).tolist()])
(fit.OUT/'body_binding_diagnosis.json').write_text(json.dumps(report,indent=2))
print('## R89 direct donor chest binding',report,flush=True)
