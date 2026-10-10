"""Fresh no-wind native cape on R142 actions; protected R137 upright seed."""
import sys, os, json, hashlib, shutil
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

O=Path(__file__).resolve().parent; R=O.parents[3]; W=O/'_work'
sys.path[:0]=[str(R/'art/border_rider/candidates/shared_mount'),str(R/'art/border_rider/review/lance_riding_r133')]
import capture_baked_r112 as capture
import refit_r133 as refit
recipe=refit.recipe
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    kind=sys.argv[sys.argv.index('--')+1]
    assert kind in ('entry_gallop_stop','attentive')
    shot='movement_shot' if kind=='entry_gallop_stop' else 'attentive_shot'
    rec=json.loads((O/(kind+'_native_receipt.json')).read_text(encoding='utf-8'))
    native=R/rec['candidate'];assert sha(native)==rec['candidate_sha256']
    old=json.loads((R/'art/border_rider/review/upright_relaxed_cape_r137/idle_loop_receipt.json').read_text(encoding='utf-8'))
    seed=Path(old['candidate']);assert sha(seed)==old['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(seed));sc=bpy.context.scene;sc.frame_set(1691)
    capes=[o for o in sc.objects if o.type=='MESH' and len(o.data.vertices)==735 and not o.hide_render and ('Cloth' in o.name or 'Mantle' in o.name)]
    assert len(capes)==1,[o.name for o in capes]
    cape=capes[0]
    # Native points before surface subdivision. Source file remains untouched.
    for m in cape.modifiers:m.show_viewport=False
    bpy.context.view_layer.update()
    ev=cape.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    pattern=np.array([tuple(ev.matrix_world@v.co) for v in mesh.vertices],dtype=np.float32);ev.to_mesh_clear()
    assert pattern.shape==(735,3)
    seed_name=cape.name
    inputs=json.loads((O/'inputs.json').read_text(encoding='utf-8'))
    relaxed=inputs['sources']['relaxed'];source=R/relaxed['candidate'];assert sha(source)==relaxed['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source));bpy.context.scene.frame_set(1)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];oldchest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    bpy.ops.wm.open_mainfile(filepath=str(native));bpy.context.scene.frame_set(1)
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];newchest=rig.matrix_world@rig.pose.bones['spine_03'].matrix
    transport=newchest@oldchest.inverted()
    pattern=np.array([tuple(transport@Vector(row)) for row in pattern],dtype=np.float32)
    seedpath=W/(kind+'_cape_seed.npz');assert not seedpath.exists()
    np.savez_compressed(seedpath,pattern=pattern)
    shutil.copyfile(seedpath,W/'cape_input_r133.npz')
    os.environ['BR_ONE_SHOT_HOLD']='30'
    recipe.SHOT=shot
    sys.argv=['blender','--',shot,O.name,'1'];capture.main()
    receipt=O/(shot+'_capture_receipt.json');cap=json.loads(receipt.read_text(encoding='utf-8'))
    candidate=Path(cap['candidate']);assert sha(candidate)==cap['candidate_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(candidate))
    recipe.OUT=O;recipe.WORK=W/'segmented';recipe.SHOT=shot;recipe.CYCLES=1
    refit.OUT=O;refit.WORK=recipe.WORK;refit.SPEAR_CARRY=False;refit.ONE_SHOT_HOLD=30
    refit.COLLISION_THICKNESS={'VikingShiel':.02}
    def extra(enable,armor,armstates,clock):
        enable(bpy.data.objects['BR_R89_Display_R136_Case'],'exact saddle-fixed case')
    refit.EXTRA_COLLIDERS=extra
    recipe.render=lambda *args:None
    sys.argv=['blender','--','round'];refit.main()
    result=json.loads((O/(shot+'_receipt.json')).read_text(encoding='utf-8'))
    provenance={'schema':'r142-native-cape-input/1','kind':kind,'source':str(seed),'source_sha256':old['candidate_sha256'],
        'source_frame':1691,'source_mesh':seed_name,'native_vertices':735,'seed':seedpath.relative_to(R).as_posix(),'seed_sha256':sha(seedpath),
        'chest_transport':list(map(list,transport)),'native_action_sha256':rec['candidate_sha256'],
        'candidate':result['candidate'],'candidate_sha256':result['candidate_sha256'],'max_contacts':result['max_contacts'],
        'scope':'Fresh native cloth bake for complete review; no source geometry, hands, mounts or material changes.',
        'cloth_loop_certified':False,'installed':False}
    (O/(kind+'_cape_provenance.json')).write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
    assert sha(seed)==old['candidate_sha256'] and sha(native)==rec['candidate_sha256']
    print('## R142 CAPE COMPLETE',kind,result['max_contacts'],flush=True)
if __name__=='__main__':main()
