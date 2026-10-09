"""Read-only audit of display drops versus hidden physics helpers."""
import json
import hashlib
import sys
from pathlib import Path
import bpy
import numpy as np
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'runtime/preview/tools'))
import unit_icon_bearer_final as base
import icon_bearer_spathion as gear
rows={}
for key in ('arrow','melee'):
    stem,digest,blocks=base.SCENES[key]
    bpy.ops.wm.open_mainfile(filepath=str(base.ROOT/stem/(stem+'_LOCAL.blend')))
    targets=[bpy.data.objects[n] for n in ('IB_Spathion', 'IB_Scabbard',
        'IB_R90_Death_'+('Arrow' if key=='arrow' else 'Melee')+'_RB_Sword')]
    rep=[]
    for o in targets:
        action=o.animation_data.action if o.animation_data else None
        rep.append(dict(name=o.name,rigidBody=o.rigid_body.type if o.rigid_body else None,hidden=o.hide_render,
            collisionSource=bool(o.get('collision_source')),constraints=[(c.name,c.type) for c in o.constraints],
            hideKeys=[dict(path=f.data_path,keys=[list(k.co) for k in f.keyframe_points]) for f in action.fcurves if f.data_path=='hide_render'] if action else []))
    world=bpy.context.scene.rigidbody_world
    source_rep=json.loads((base.ROOT/stem/'receipt.json').read_text())
    body=json.loads((base.ROOT/stem/'body_receipt.json').read_text())
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
    rig.animation_data.action=bpy.data.actions[source_rep['action']]
    native={r['object'] for r in source_rep['native_cloths']}
    for o in bpy.data.objects:
        if o.get('collision_source'):o.hide_viewport=True
        for m in o.modifiers:
            if m.type=='CLOTH':m.show_viewport=o.name in native;m.show_render=m.show_viewport
        if o.hide_render and any(m.type=='CLOTH' for m in o.modifiers):o.hide_viewport=True
    bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
    def snapshot(frame):
        bpy.context.scene.frame_set(int(frame),subframe=frame-int(frame))
        bpy.context.view_layer.update();deps=bpy.context.evaluated_depsgraph_get();h=hashlib.sha256()
        for bone in rig.pose.bones:
            h.update(np.array(bone.matrix,dtype=np.float32).tobytes())
        for o in sorted(bpy.data.objects,key=lambda o:o.name):
            if o.hide_render:continue
            ev=o.evaluated_get(deps)
            h.update(o.name.encode());h.update(np.array(ev.matrix_world,dtype=np.float32).tobytes())
            if o.type=='MESH' and o not in targets:
                mesh=ev.to_mesh(preserve_all_data_layers=True,depsgraph=deps)
                a=np.empty(len(mesh.vertices)*3,dtype=np.float32);mesh.vertices.foreach_get('co',a)
                h.update(a.tobytes());ev.to_mesh_clear()
        return h.hexdigest()
    frames=body['frames']['phase_frames']
    before=[snapshot(f) for f in frames]
    receipt=gear.apply()
    after=[snapshot(f) for f in frames]
    assert before==after,'Visible motion or native cloth changed'
    assert world.point_cache.is_baked
    assert targets[-1].hide_render and not any(f.data_path=='hide_render' for f in targets[-1].animation_data.action.fcurves)
    rows[key]=dict(props=rep,rigidWorld=bool(world),baked=world.point_cache.is_baked if world else None,
                   phaseChecks=len(frames),visibleMotionAndNonGearEvaluatedMeshesExact=True,
                   phaseHashes=before,replacement=receipt,
                   explanation='IB_Spathion is the keyed visible drop; RB_Sword stays hidden with baked simulation. No rebake/save.')
    print(key,rows[key],flush=True)
(HERE/'death_cache_audit.json').write_text(json.dumps(rows,indent=2)+'\n')
