"""Static fitted proposal. Preserve native animation mounts and all original body/hand data."""
import json, math, sys, hashlib
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

ROOT=Path(__file__).resolve().parents[3]
DONOR=ROOT/'art/icon_bearer/review/spathion_fit_r1/CURRENT.json'

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def components(mesh,slot):
    ids={v for f in mesh.polygons if f.material_index==slot for v in f.vertices};adj={i:set() for i in ids}
    for f in mesh.polygons:
        if f.material_index==slot:
            for a,b in zip(f.vertices,list(f.vertices[1:])+[f.vertices[0]]):adj[a].add(b);adj[b].add(a)
    out=[]
    while ids:
        seed=ids.pop();todo=[seed];seen={seed}
        while todo:
            for i in adj[todo.pop()]:
                if i not in seen:seen.add(i);ids.discard(i);todo.append(i)
        out.append([mesh.vertices[i].co.copy() for i in seen])
    return sorted(out,key=lambda co:max(v.z for v in co)-min(v.z for v in co),reverse=True)

def fit():
    record=json.loads(DONOR.read_text());source=Path(record['native_candidate'])
    assert record['revision']=='R3' and sha(source)==record['native_candidate_sha256'],'Icon Bearer donor changed'
    old=bpy.data.objects['Vanguard_Sword'];scabbard=bpy.data.objects['Vanguard_Belt_Scabbard'];sheathed=bpy.data.objects['Vanguard_Sword_Sheathed']
    was_drawn=not old.hide_render
    rig=old.parent;hand=rig.pose.bones[old.parent_bone]
    grasp=json.loads((ROOT/'art/shared_humanoid/candidates/grip_wrap_solver/uniform_neutral_cup/power_grip_hand_local.json').read_text())
    palm=rig.matrix_world@hand.matrix@Vector(grasp['body_sockets']['right_palm_power_grip']['translation_m'])
    anchor=old.matrix_world.inverted()@palm
    slots=[i for i,m in enumerate(scabbard.data.materials) if m and 'Leather' in m.name];assert len(slots)==1
    tube=components(scabbard.data,slots[0])[0];z=min(v.z for v in tube);rim=[v for v in tube if abs(v.z-z)<1e-5];assert len(rim)>=8
    mouth=sum(rim,Vector())/len(rim)
    col=bpy.data.collections.new('Vanguard_R129_Spathion_Proposal');bpy.context.scene.collection.children.link(col)
    with bpy.data.libraries.load(str(source),link=False) as (available,target):
        # Blender mutates target.objects' list into datablocks on context exit.
        # Keep immutable original names for the object/anchor map.
        names=tuple(n for n in available.objects if n.startswith(('Drawn_','Sheathed_')) or n in ['SPATHION_DRAWN__grip_origin','SPATHION_SHEATHED__mouth_grip_origin'])
        target.objects=list(names)
    objects=dict(zip(names,target.objects));assert all(objects.values())
    assert all(isinstance(n,str) for n in objects) and 'SPATHION_DRAWN__grip_origin' in objects and 'SPATHION_SHEATHED__mouth_grip_origin' in objects
    for ob in objects.values():col.objects.link(ob)
    drawn=objects['SPATHION_DRAWN__grip_origin'];hip=objects['SPATHION_SHEATHED__mouth_grip_origin']
    # Actual R3 shortened wood section, not the raw R11 root origin, supplies the grip centre.
    grip=objects['Drawn_Continuous_rounded_grip_and_pommel']
    wood=[i for i,m in enumerate(grip.data.materials) if m and 'wood' in m.name.lower()];assert len(wood)==1
    ids={i for f in grip.data.polygons if f.material_index in wood for i in f.vertices}
    local=[grip.matrix_basis@grip.data.vertices[i].co for i in ids]
    grip_center=Vector((0,0,(min(v.z for v in local)+max(v.z for v in local))/2))
    drawn.parent=old;drawn.parent_type='OBJECT';drawn.parent_bone='';drawn.matrix_parent_inverse=Matrix.Identity(4)
    drawn.matrix_basis=Matrix.Translation(anchor-grip_center)
    hip.parent=scabbard;hip.parent_type='OBJECT';hip.parent_bone='';hip.matrix_parent_inverse=Matrix.Identity(4)
    hip.matrix_basis=Matrix.Translation(mouth-Vector((0,0,.096)))
    # Convert fittings in unit-local copies. Original donor geometry/materials stay intact.
    copies={}
    for ob in objects.values():
        if ob.type!='MESH':continue
        for i,mat in enumerate(list(ob.data.materials)):
            if mat and ('brass' in mat.name.lower() or 'gold' in mat.name.lower()):
                if mat not in copies:
                    steel=mat.copy();steel.name='Vanguard_R129_Armor_Steel_Fittings'
                    bs=steel.node_tree.nodes.get('Principled BSDF');assert bs
                    bs.inputs['Base Color'].default_value=(.26,.27,.28,1);bs.inputs['Metallic'].default_value=.9;bs.inputs['Roughness'].default_value=.29
                    copies[mat]=steel
                ob.data.materials[i]=copies[mat]
    scabbard_parts={'Sheathed_Brass_chape','Sheathed_Leather_over_wood_core','Sheathed_Lower_brass_suspension_band','Sheathed_Lower_suspension_ring','Sheathed_Upper_brass_suspension_band','Sheathed_Upper_leather_hanger','Sheathed_Upper_suspension_ring'}
    for name,ob in objects.items():
        if ob.type!='MESH':continue
        ob.hide_render=(name.startswith('Drawn_') and not was_drawn) or (name.startswith('Sheathed_') and name not in scabbard_parts and was_drawn)
        ob.hide_set(False)
    old.hide_render=True;scabbard.hide_render=True;sheathed.hide_render=True
    # Existing small leather suspension stays in the same belt frame, joining the retained mount.
    bpy.context.view_layer.update()
    fitted_palm=drawn.matrix_world@grip_center
    assert (fitted_palm-palm).length<1e-6
    assert ((hip.matrix_world@Vector((0,0,.096)))-(scabbard.matrix_world@mouth)).length<1e-6
    return dict(donor_sha256=sha(source),donor_revision='Icon Bearer R3 fitted spathion',drawn=was_drawn,
                original_palm_world=list(palm),new_grip_center_local=list(grip_center),grip_error_m=(fitted_palm-palm).length,
                sheath_mouth_local=list(mouth),drawn_parent=old.name,sheath_parent=scabbard.name,
                fittings=[m.name for m in copies.values()],added_objects=len(objects),
                limits='Saved rest only; complete action contacts, suspension fit and death visibility require subsequent review.')
