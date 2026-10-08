"""Fast saved-scene fitting proof before complete native action review."""
from pathlib import Path
import sys,json,hashlib
sys.dont_write_bytecode=True
import bpy
from mathutils import Vector
H=Path(__file__).resolve().parent;O=Path('D:/CodexArt/shcde-mameluke-design/design_r62');O.mkdir(parents=True,exist_ok=True)
tools=H.parents[1]/'tools';assert (tools/'gear_kit.py').exists()
sys.path[:0]=[str(H),str(tools)]
import mount,gear_kit as gk
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];shield=bpy.data.objects['Mameluke_Seljuk_Eagle_Shield_R28'];lance=bpy.data.objects['Mameluke_Arabic_Lance_R42']
old=mount.audit(shield,lance)
try:mount.require_diagonal(old)
except AssertionError:red=True
else:red=False
assert red,'Rejected upright carry unexpectedly passes diagonal guard'
before={o.name:o.matrix_world.copy() for o in bpy.context.scene.objects}
rel,info=mount.fit(rig,shield,lance);lance.matrix_world=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@rel
bpy.context.view_layer.update();after=mount.audit(shield,lance);mount.require_diagonal(after)
assert all(o.matrix_world==before[o.name] for o in bpy.context.scene.objects if o!=lance)
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
bpy.context.scene.cycles.device='GPU';cam=bpy.context.scene.camera
for name,d in [('back',(-.55,-.83,-.2)),('side',(-1,0,-.12)),('game',(0,.866,-.5))]:
    gk.aim_camera(cam,Vector((0,0,1.55)),Vector(d),4.25);gk.render_png(cam,O/f'first_{name}.png',(640,640))
(H/'first_receipt.json').write_text(json.dumps(dict(failed_source='5ddbc0d2 / R61',source=str(bpy.data.filepath),baseline=old,rejected_by_diagonal_guard=red,candidate=after,mount=info,rel_spine=list(map(list,rel)),unrelated_transforms_unchanged=True,author_review='pending',installed=False),indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(O/'Mameluke_R62_Diagonal_Static_Proof.blend'))
print('## R62 diagonal red/green',old,after,flush=True)
