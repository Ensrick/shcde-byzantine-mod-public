"""R2: verify actual sheath component; bridge its suspension to the unit belt."""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0,str(REPO/'art/shared_gear/spathion_r1'))
from append_asset import append_spathion

def leather_components(mesh):
    slots={i for i,m in enumerate(mesh.materials) if m and 'Leather' in m.name}
    ids={i for p in mesh.polygons if p.material_index in slots for i in p.vertices}
    adj={i:set() for i in ids}
    for p in mesh.polygons:
        if p.material_index in slots:
            for a,b in zip(p.vertices,list(p.vertices[1:])+[p.vertices[0]]):
                adj[a].add(b);adj[b].add(a)
    out=[]
    while ids:
        seed=ids.pop();seen={seed};todo=[seed]
        while todo:
            for k in adj[todo.pop()]:
                if k not in seen:seen.add(k);ids.discard(k);todo.append(k)
        out.append([mesh.vertices[i].co.copy() for i in seen])
    return sorted(out,key=lambda co:max(v.z for v in co)-min(v.z for v in co),reverse=True)

def ring_center(co,z):
    rim=[v for v in co if abs(v.z-z)<1e-5]
    assert len(rim)>=8,'Empty or incomplete measured cross-section'
    return sum(rim,Vector())/len(rim)

def fit():
    old_sword=bpy.data.objects['IB_Spathion'];old_sheath=bpy.data.objects['IB_Scabbard']
    manifest=__import__('json').loads((REPO/'art/shared_humanoid/candidates/grip_wrap_solver/'
                                     'uniform_neutral_cup/power_grip_hand_local.json').read_text())
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];hand=rig.pose.bones['hand_r']
    palm=rig.matrix_world@hand.matrix@Vector(manifest['body_sockets']['right_palm_power_grip']['translation_m'])
    anchor=old_sword.matrix_world.inverted()@palm
    components=leather_components(old_sheath.data)
    assert len(components)==2,'Expected original leather tube plus belt strap'
    tube,strap=components
    body_span=max(v.z for v in tube)-min(v.z for v in tube)
    strap_span=max(v.z for v in strap)-min(v.z for v in strap)
    assert body_span>.70 and .09<strap_span<.11,(body_span,strap_span)
    mouth=ring_center(tube,min(v.z for v in tube))
    belt=ring_center(strap,min(v.z for v in strap))
    # Regression: the R1 minimum of ALL leather is the strap, 9cm above the
    # opening. It must never be treated as the tube mouth.
    wrong=min(v.z for c in components for v in c)
    assert abs(mouth.z-wrong-.09)<1e-5
    assert abs(mouth.x)<1e-6 and abs(mouth.y)<1e-6
    drawn_local=Matrix.Translation(anchor)@Matrix.Rotation(math.pi/2,4,'Z')
    sheath_local=Matrix.Translation(mouth-Vector((0,0,.096)))@Matrix.Rotation(-math.pi/2,4,'Z')
    col=bpy.data.collections.new('IB_Spathion_R11_Proposed');bpy.context.scene.collection.children.link(col)
    kit=append_spathion(col)
    for root,parent,local in ((kit['drawn_root'],old_sword,drawn_local),(kit['sheathed_root'],old_sheath,sheath_local)):
        root.parent=parent;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=local
        root['unit_fit']='Icon Bearer R2; proposed, not export-approved'
    for obj in kit['sheathed_sword']:obj.hide_render=True;obj.hide_set(True)
    old_sword.hide_render=True;old_sheath.hide_render=True
    old_sword.display_type='WIRE';old_sheath.display_type='WIRE'
    # Unit-local leather bridge; the shared sword/scabbard meshes stay intact.
    # Existing belt endpoint and the new hanger's upper endpoint are measured
    # in the retained old hip mount's frame, not guessed world translations.
    end=sheath_local@Vector((.041,0,.127))
    axis=(end-belt).normalized()
    normal=Vector((1,0,0));wide=axis.cross(normal).normalized();normal=wide.cross(axis).normalized()
    corners=[p+sx*.012*wide+sy*.002*normal for p in (belt,end) for sx,sy in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    mesh=bpy.data.meshes.new('IB_R2_Belt_Suspension_Bridge_Mesh')
    mesh.from_pydata(corners,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])
    mesh.materials.append(bpy.data.materials['Vanguard_Scabbard_Leather'])
    bridge=bpy.data.objects.new('IB_R2_Belt_Suspension_Bridge',mesh);col.objects.link(bridge)
    bridge.parent=old_sheath;bridge.matrix_parent_inverse=Matrix.Identity(4);bridge.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    return kit,dict(palm_world_m=list(palm),old_weapon_anchor_m=list(anchor),old_sheath_mouth_local_m=list(mouth),
                    old_belt_anchor_local_m=list(belt),new_hanger_endpoint_in_hip_mount_m=list(end),
                    belt_bridge_length_m=(end-belt).length,original_leather_component_spans_m=[body_span,strap_span],
                    r1_wrong_opening_error_m=mouth.z-wrong,rigid_roll_degrees=90,scabbard_roll_degrees=-90,
                    new_grip_scale=[1,1,1],source_proportions_unchanged=True,
                    drawn_local=[list(r) for r in drawn_local],sheath_local=[list(r) for r in sheath_local])
