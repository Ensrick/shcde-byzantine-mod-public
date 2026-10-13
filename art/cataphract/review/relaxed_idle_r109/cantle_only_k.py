"""Use R90's documented stable cantle contact, not its rejected full saddle."""
from pathlib import Path
import bpy,sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
rec=read(H/'head_turn_setup_receipt_J.json');p=R/rec['setup'];assert sha(p)==rec['setup_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));cape=bpy.data.objects['R109_Current_Idle_Cloth'];m=next(m for m in cape.modifiers if m.type=='CLOTH');collection=m.collision_settings.collection
for name in ['Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel']:
    ob=bpy.data.objects['R109 Collider '+name];collection.objects.unlink(ob);ob.hide_viewport=True
assert 'R109 Collider Cataphract_R6_Curved_Cantle' in collection.objects
bpy.context.scene.frame_set(0);bpy.context.view_layer.update();retain();bpy.context.preferences.filepaths.save_version=0
dest=W/'head_turn_Native_Setup_K.blend';assert not dest.exists();bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
new=dict(rec);new.update(setup=dest.relative_to(R).as_posix(),setup_sha256=sha(dest),cache_version='K',
    cloth_solver=rec['cloth_solver']+' Only the native curved cantle contacts the drape; seat/pommel excluded from simulation in accordance with R90 full-saddle rejection. All actual saddle surfaces remain in final clipping checks.',
    omitted_simulation_surfaces=['Cataphract_R6_Curved_Saddle_Seat','Cataphract_R6_Curved_Pommel'])
(H/'head_turn_setup_receipt_K.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
(H/'head_turn_setup_receipt.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
print('## R109 documented exterior/cantle source setup saved',flush=True)
