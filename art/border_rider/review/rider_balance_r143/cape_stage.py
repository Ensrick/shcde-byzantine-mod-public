"""Fresh no-wind native cape on the compensated complete R143 action."""
import sys,os,json,hashlib,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work'
P=R/'art/border_rider/review/spear_movement_transition_r142'
sys.path[:0]=[str(R/'art/border_rider/candidates/shared_mount'),str(R/'art/border_rider/review/lance_riding_r133')]
import capture_baked_r112 as capture,refit_r133 as refit
recipe=refit.recipe
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    rec=json.loads((O/'entry_gallop_stop_native_receipt.json').read_text(encoding='utf-8'))
    native=R/rec['candidate'];assert sha(native)==rec['candidate_sha256']
    old=json.loads((R/'art/border_rider/review/upright_relaxed_cape_r137/idle_loop_receipt.json').read_text(encoding='utf-8'))
    seed=Path(old['candidate']);assert sha(seed)==old['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(seed));bpy.context.scene.frame_set(1691)
    capes=[o for o in bpy.context.scene.objects if o.type=='MESH' and len(o.data.vertices)==735 and not o.hide_render and ('Cloth' in o.name or 'Mantle' in o.name)]
    assert len(capes)==1,[o.name for o in capes]
    cape=capes[0];seed_name=cape.name
    for m in cape.modifiers:m.show_viewport=False
    bpy.context.view_layer.update();ev=cape.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    pattern=np.array([tuple(ev.matrix_world@v.co) for v in mesh.vertices],dtype=np.float32);ev.to_mesh_clear();assert pattern.shape==(735,3)
    parent=json.loads((P/'entry_gallop_stop_native_receipt.json').read_text(encoding='utf-8'))
    original=R/parent['candidate'];assert sha(original)==parent['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(original));bpy.context.scene.frame_set(1)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];oldchest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    bpy.ops.wm.open_mainfile(filepath=str(native));bpy.context.scene.frame_set(1)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];transport=(rig.matrix_world@rig.pose.bones['spine_03'].matrix)@oldchest.inverted()
    assert np.abs(np.asarray(transport)-np.eye(4)).max()<5e-6,'Idle seed must retain original posture'
    pattern=np.array([tuple(transport@Vector(row)) for row in pattern],dtype=np.float32)
    seedpath=W/'entry_gallop_stop_cape_seed.npz';assert not seedpath.exists()
    np.savez_compressed(seedpath,pattern=pattern);shutil.copyfile(seedpath,W/'cape_input_r133.npz')
    os.environ['BR_ONE_SHOT_HOLD']='30';shot='balance_shot';recipe.SHOT=shot
    sys.argv=['blender','--',shot,O.name,'1'];capture.main()
    captured=json.loads((O/(shot+'_capture_receipt.json')).read_text(encoding='utf-8'))
    candidate=Path(captured['candidate']);assert sha(candidate)==captured['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    recipe.OUT=O;recipe.WORK=W/'segmented';recipe.SHOT=shot;recipe.CYCLES=1
    refit.OUT=O;refit.WORK=recipe.WORK;refit.SPEAR_CARRY=False;refit.ONE_SHOT_HOLD=30
    refit.COLLISION_THICKNESS={'VikingShiel':.02}
    def extra(enable,armor,armstates,clock):
        enable(armor,'exact original keyed armor surface')
        enable(bpy.data.objects['BR_R89_Display_R136_Case'],'exact saddle-fixed case')
    refit.EXTRA_COLLIDERS=extra;recipe.render=lambda *args:None
    sys.argv=['blender','--','round'];refit.main()
    result=json.loads((O/(shot+'_receipt.json')).read_text(encoding='utf-8'))
    # Shared Blender helpers use Windows text defaults. Canonicalize only this
    # new scoped metadata so committed receipts retain their literal SHA hashes.
    # Native blends, caches, samples and every preceding round stay untouched.
    for p in O.glob('*.json'):p.write_bytes(p.read_bytes().replace(b'\r\n',b'\n'))
    provenance={'schema':'r143-native-cape-input/1','source':str(seed),'source_sha256':old['candidate_sha256'],'source_frame':1691,
        'source_mesh':seed_name,'native_vertices':735,'seed':seedpath.relative_to(R).as_posix(),'seed_sha256':sha(seedpath),'chest_transport':list(map(list,transport)),
        'native_action_sha256':rec['candidate_sha256'],'candidate':result['candidate'],'candidate_sha256':result['candidate_sha256'],
        'max_contacts':result['max_contacts'],'scope':'Fresh no-wind cloth with exact moving armor/case colliders. Original seed, native action and prior bake untouched.',
        'cloth_loop_certified':False,'installed':False}
    (O/'cape_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8',newline='\n')
    assert sha(seed)==old['candidate_sha256'] and sha(original)==parent['candidate_sha256'] and sha(native)==rec['candidate_sha256']
    assert not any(result['max_contacts'].values()),'Native cape surface crossings require review; retain candidate, do not promote'
    print('## R143 FRESH CAPE',result['max_contacts'],flush=True)

if __name__=='__main__':main()
