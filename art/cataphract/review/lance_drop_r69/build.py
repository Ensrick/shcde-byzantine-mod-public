"""Replace only the released lance track in the exact reviewed R68 scene."""
from pathlib import Path
import bpy,json,numpy as np,hashlib
from mathutils import Matrix
H=Path(__file__).resolve().parent;OLD=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/border_death_r68');W=OLD.parent/'lance_drop_r69'
src=OLD/'Cataphract_Ordinary_Death_R68_Preview.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(src)=='0940aaf8fdefb047819e7fb81f5e742272af387a62ac6bc18eb82d3bd52cd1b2'
bpy.ops.wm.open_mainfile(filepath=str(src));o=bpy.data.objects['Cataphract_Lance'];s=bpy.context.scene
track=np.load(W/'centered_drop.npz')['world'][:193].copy()
# Source attached transform is preserved exactly. Dynamics have settled by153;
# static corpse hold keeps sub-micron Bullet creep out of exported poses.
track[153:]=track[152]
o.animation_data_clear();o.rotation_mode='QUATERNION';assert o.parent is None and len(o.constraints)==0
prev=None
for f,m in enumerate(track,1):
 loc,q,scale=Matrix(m).decompose()
 if prev:q.make_compatible(prev)
 o.location=loc;o.rotation_quaternion=q;o.scale=scale;prev=q.copy()
 for prop in ['location','rotation_quaternion','scale']:o.keyframe_insert(prop,frame=f)
for fc in o.animation_data.action.fcurves:
 for k in fc.keyframe_points:k.interpolation='LINEAR'
o.animation_data.action.name='R69 Centered Native Lance Drop'
s.frame_set(1);out=W/'Cataphract_Ordinary_Death_R69_Preview.blend';bpy.ops.wm.save_as_mainfile(filepath=str(out))
(H/'scene_receipt.json').write_text(json.dumps({'scene':str(out),'sha256':sha(out),'source':str(src),'source_sha256':sha(src),'changed':'Only Cataphract_Lance animation; centered native Bullet proxy mapped back to original origin. Original mesh/material/wholebody/garments unchanged.','frames':[1,193],'fps':40,'cache_sha256':sha(W/'centered_drop.npz'),'physics_scope':'mass center at shaft midpoint1.65m, not butt; actual hull/floor/animated original body meshes; native40substeps100iterations','hold':'Actual physically settled frame153 retained153..193; native400-frame cache retained for convergence inspection.','status':'PROPOSED / author review pending','installation':False},indent=2))
print('## saved',str(out),sha(out),flush=True)
