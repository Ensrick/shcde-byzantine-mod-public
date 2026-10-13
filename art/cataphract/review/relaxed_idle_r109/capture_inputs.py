"""Capture protected native idle inputs without creating or running a cloth solve."""
from pathlib import Path
import bpy, sys, json, numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
approval=read(H.parent/'helmet_steel_r108/author_approval.json');p=R/approval['scene'];assert sha(p)==approval['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));bpy.context.scene.frame_set(0);bpy.context.view_layer.update()
helmet_graphs=[graph(slot.material) for slot in bpy.data.objects['R93_Cataphract_Helmet'].material_slots]
for mode in ['head_turn','head_shake']:
    input_path=W/f'{mode}_input_A.npz';protected_path=W/f'{mode}_protected.json'
    assert not input_path.exists() and not protected_path.exists(),'Use a fresh owned output directory, preserving previous inputs.'
    rec=read(H.parent/'current_rest_r97'/f'{mode}_scene_receipt.json');p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
    assets=protected();rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];poses=[];chests=[];cape=[];plume=[];helmets=[]
    for f in range(145):
        s.frame_set(f);bpy.context.view_layer.update()
        poses.append({o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'})
        chests.append(np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix))
        cape.append(raw(bpy.data.objects['R97_Cataphract_Native_Cloth_Cloak_R1']))
        plume.append(raw(bpy.data.objects['R97_Cataphract_Plume']));helmets.append(np.array(bpy.data.objects['R97_Cataphract_Helmet'].matrix_world))
    np.savez_compressed(input_path,cape=cape,plume=plume,helmets=helmets,chests=chests)
    protected_path.write_text(json.dumps({'assets':assets,'rigs':poses,'source':rec,'helmet_graphs':helmet_graphs},indent=2)+'\n',encoding='utf8')
    print('## R109 protected source inputs captured',mode,flush=True)
