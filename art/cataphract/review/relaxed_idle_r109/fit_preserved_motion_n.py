"""Fit approved rest drape, retaining the original idle's full secondary motion.

This is cache adaptation, NOT a new cloth simulation or convergence claim.
Use only on the original complete relaxed-idle sources, never on a gait.
"""
from pathlib import Path
import bpy, sys, json, numpy as np
from mathutils import Matrix
sys.path.insert(0,str(Path(__file__).resolve().parent))
from native import *
appearance=read(H.parent/'cape_restore_r90/scene_receipt.json')
approval=read(H.parent/'cape_restore_r90/author_approval.json')
p=R/appearance['scene'];assert sha(p)==appearance['scene_sha256']==approval['scene_sha256']
bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];ob=bpy.data.objects['Cataphract_Native_Cloth_Cloak_R1']
chest=np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix)
static=raw(ob);assert static.shape==(285,3)
static_local=(np.c_[static,np.ones(285)]@np.linalg.inv(chest).T)[:,:3]
topology=[list(p.vertices) for p in ob.data.polygons]
uv={x.name:[list(v.uv) for v in x.data] for x in ob.data.uv_layers}
pattern=np.array([list(v.co) for v in ob.data.shape_keys.key_blocks['Tailored_flat_rest_pattern'].data])
pattern_sha=c.digest(pattern.tolist())
helmet_approval=read(H.parent/'helmet_steel_r108/author_approval.json')
assert sha(R/helmet_approval['scene'])==helmet_approval['scene_sha256']
helmet_graphs=read(W/'head_turn_protected.json')['helmet_graphs']
for mode in ['head_turn','head_shake']:
    destination=W/f'{mode}_fitted_preserved_cloth_N.npz';assert not destination.exists()
    rec=read(H.parent/'current_rest_r97'/f'{mode}_scene_receipt.json')
    p=R/rec['scene'];assert sha(p)==rec['scene_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(p));s=bpy.context.scene;s.frame_set(0);bpy.context.view_layer.update()
    source=bpy.data.objects['R97_Cataphract_Native_Cloth_Cloak_R1'];rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    assert topology==[list(p.vertices) for p in source.data.polygons]
    assert uv=={x.name:[list(v.uv) for v in x.data] for x in source.data.uv_layers}
    original=protected();poses=[];chests=[];points=[];plumes=[];heads=[]
    for f in range(145):
        s.frame_set(f);bpy.context.view_layer.update()
        points.append(raw(source));chests.append(np.array(rig.matrix_world@rig.pose.bones['spine_03'].matrix))
        plumes.append(raw(bpy.data.objects['R97_Cataphract_Plume']));heads.append(np.array(bpy.data.objects['R97_Cataphract_Helmet'].matrix_world))
        poses.append({o.name:c.rig_hash(o) for o in s.objects if o.type=='ARMATURE'})
    chests=np.array(chests);points=np.array(points)
    local=np.array([(np.c_[q,np.ones(285)]@np.linalg.inv(m).T)[:,:3] for q,m in zip(points,chests)])
    # Same constant chest-local base fit throughout: never filter or alter
    # the original library-driven body's motion or the free cloth trajectories.
    offset=static_local-local[0]
    offset[:15]=0;offset[15:30]*=.5
    fitted_local=local+offset[None]
    fitted=np.array([(np.c_[q,np.ones(285)]@m.T)[:,:3] for q,m in zip(fitted_local,chests)])
    assert np.max(np.abs(fitted[:,:15]-points[:,:15]))<1e-6
    displacement_error=float(np.max(np.abs((fitted_local-fitted_local[0])-(local-local[0]))))
    assert displacement_error<1e-12
    seam=float(np.linalg.norm(fitted[-1]-fitted[0],axis=1).max());assert seam<4e-6,seam
    np.savez_compressed(destination,last_cycle=fitted,source=points,chests=chests,local_offset=offset,pattern=pattern)
    if mode=='head_shake':
        saved=W/f'{mode}_protected.json'
        if saved.exists():
            expected=read(saved);assert expected['assets']==original and expected['rigs']==poses and expected['source']['scene_sha256']==rec['scene_sha256']
            data=np.load(W/f'{mode}_input_A.npz')
            assert np.max(np.abs(data['plume']-plumes))<3e-6 and np.max(np.abs(data['chests']-chests))<3e-6
        else:
            np.savez_compressed(W/f'{mode}_input_A.npz',cape=points,plume=plumes,helmets=heads,chests=chests)
            saved.write_text(json.dumps({'assets':original,'rigs':poses,'source':rec,'helmet_graphs':helmet_graphs},indent=2)+'\n',encoding='utf8')
    targets=read(H/'head_turn_setup_receipt_M.json')['colliders']
    new={'cache_version':'N','source':rec['scene'],'source_sha256':rec['scene_sha256'],
         'cache':destination.relative_to(R).as_posix(),'cache_sha256':sha(destination),
         'method':'Original native R46/R48 secondary cache: constant chest-local fit to approved R90 static drape; full original local displacement preserved. Not a fresh simulation.',
         'static_drape':appearance['scene'],'static_drape_sha256':appearance['scene_sha256'],
         'colliders':targets,'physical_pattern_sha256':pattern_sha,'period_frames':144,
         'source_local_motion_difference_m':displacement_error,'raw_loop_seam_m':seam,
         'fitted_offset_max_m':float(np.linalg.norm(offset,axis=1).max()),
         'status':'PROPOSED fit; requires saved actual surface contacts and complete multi-angle visual inspection. No convergence, author approval, export or install claim.'}
    (H/f'{mode}_fit_receipt_N.json').write_text(json.dumps(new,indent=2)+'\n',encoding='utf8')
    print('## R109 preserved-motion fit',mode,'max offset',new['fitted_offset_max_m'],'seam',seam,flush=True)
