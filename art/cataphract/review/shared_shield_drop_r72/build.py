"""Append accepted appearances to the unchanged shared R71 carrier action."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
import bpy,numpy as np
from mathutils import Matrix
import gear_kit as gk

assert sha(SOURCE)==EXPECTED
W.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(SOURCE));set_frame(1)
carrier=bpy.data.objects['Cataphract_Shield']
original_objects=set(bpy.data.objects)
material_lifetime={m.name:{'users':m.users,'fake_user':m.use_fake_user} for m in bpy.data.materials}
# Retain even unused source datablocks when Blender saves/reopens the candidate.
# This changes storage lifetime only, not shader nodes, values or assignments.
for m in bpy.data.materials:m.use_fake_user=True
for image in bpy.data.images:image.use_fake_user=True
catalog=json.loads((R/'art/cataphract/shields/current_review_catalog.json').read_text(encoding='utf-8'))
round_manifest=json.loads((R/'art/cataphract/review/current_round_r40/manifest.json').read_text(encoding='utf-8'))
variants=[]
geometry=[]
for i,entry in enumerate(catalog['entries']):
    source=R/entry['scene'];assert sha(source)==entry['scene_sha256']
    before=set(bpy.data.objects)
    if entry['shape']=='teardrop':
        names=['Cataphract_Shield_Anchor','Cataphract_Variant_Board','Cataphract_Variant_Paint']
        with bpy.data.libraries.load(str(source),link=False) as (src,dst):
            assert all(n in src.objects for n in names);dst.objects=names
        anchor,*parts=dst.objects
        transforms={o:(o.matrix_parent_inverse.copy(),o.matrix_basis.copy()) for o in parts}
        anchor.parent=carrier;anchor.matrix_parent_inverse=Matrix.Identity(4);anchor.matrix_basis=Matrix.Identity(4)
        keep=[anchor,*parts]
        for o in parts:
            o.parent=anchor;o.matrix_parent_inverse,o.matrix_basis=transforms[o]
    else:
        v=next(v for v in round_manifest['variants'] if v['key']==entry['key'])
        with bpy.data.libraries.load(str(source),link=False) as (src,dst):
            dst.objects=list(v['objects'].values())
        parts=list(dst.objects);keep=parts
        for o in parts:
            o.parent=carrier;o.matrix_parent_inverse=Matrix.Identity(4);o.matrix_basis=Matrix(v['fit_matrix'])
    for j,o in enumerate(keep):
        bpy.context.scene.collection.objects.link(o)
        o.name=f'R72_{i:02d}_{j:02d}'
        o.animation_data_clear();o.hide_viewport=False;o.hide_render=True;o.hide_set(True)
    for o in list(bpy.data.objects):
        if o not in before and o not in keep:bpy.data.objects.remove(o,do_unlink=True)
    bpy.context.view_layer.update()
    # Exact imported data remains unedited. Capture its static local surface.
    local=[]
    for o in parts:
        # Some accepted motifs hide the old boss with a static vertex-group MASK.
        # Preserve it. Whole-action checks must verify evaluated surfaces stay rigid.
        assert all(not (m.show_viewport or m.show_render) or
                   (m.type=='MASK' and m.mode=='VERTEX_GROUP') for m in o.modifiers)
        assert not o.constraints and not o.data.shape_keys
        v,t=gk.world_mesh(o);inv=np.array(carrier.matrix_world.inverted())
        v=(np.column_stack([v,np.ones(len(v))])@inv.T)[:,:3]
        local.append({'name':o.name,'vertices':v,'triangles':t})
    variants.append({'key':entry['key'],'shape':entry['shape'],'source':entry['scene'],'source_sha256':entry['scene_sha256'],'parts':[o.name for o in parts],'all_objects':[o.name for o in keep]})
    np.savez_compressed(W/f'local_{i:02d}.npz',**{f'{j}_{k}':part[k] for j,part in enumerate(local) for k in ['vertices','triangles']})
    geometry.append(local)

# One common carrier action remains intact. A uniform vertical landing fit
# compensates for the round shield's different thickness/attachment offset.
# It is not a separate authored action or simulation. Every round style shares
# this same correction and no geometry, rotation, X/Y path or timing changes.
round_ids=[i for i,item in enumerate(variants) if item['shape']=='sentinel_small_round']
reference=round_ids[0]
surface=np.concatenate([p['vertices'][np.unique(p['triangles'])] for p in geometry[reference]])
support=bpy.data.objects.new('R72_Round_Shared_Ground_Contact',None)
bpy.context.scene.collection.objects.link(support)
support.parent=carrier;support.matrix_parent_inverse=Matrix.Identity(4);support.matrix_basis=Matrix.Identity(4)
for i in round_ids:
    # Require actual equal contact surfaces, not just matching bounds.
    other=np.concatenate([p['vertices'][np.unique(p['triangles'])] for p in geometry[i]])
    assert np.array_equal(surface,other)
    for name in variants[i]['all_objects']:bpy.data.objects[name].parent=support
correction=[]
for n in range(1537):
    f=1+n/8;set_frame(f);m=np.array(carrier.matrix_world)
    world=(np.column_stack([surface,np.ones(len(surface))])@m.T)[:,:3]
    dz=max(0.,.001-float(world[:,2].min())) if f>=15 else 0.
    delta=carrier.matrix_world.inverted().to_3x3()@__import__('mathutils').Vector((0,0,dz))
    support.location=delta;support.keyframe_insert('location',frame=f)
    correction.append([f,dz])
for fc in support.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'

for o in original_objects:
    if o.name.startswith('R71_Teardrop_') or 'Cataphract_Round_' in o.name:
        o.hide_render=True;o.hide_set(True)
select_variant(variants,'almond_kite/chevrons_white')
# Anchors have no rendered surfaces; hide_set does not hide their children.
set_frame(1)
dest=W/'Cataphract_Shared_Shield_Drop_R72_Review.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
receipt={'source':str(SOURCE),'source_sha256':EXPECTED,'scene':str(dest),'scene_sha256':sha(dest),'variants':variants,'frames':[1,193],'fps':40,'allowed_changes':'Shield appearances and their visibility only; carrier action and every original mesh/material/body pose unchanged. No new physics.','status':'PROPOSED shared-bake compatibility review; no export/install','installed':False}
receipt['source_material_lifetime_before']=material_lifetime
receipt['datablock_lifetime_change']='Original material/image fake users enabled to preserve unused source data through save/reopen; shader values and assignments unchanged.'
receipt['round_ground_contact']={'object':support.name,'source':'Uniform world-Z lift only where the common bake would cross the ground, after release; all seven round styles share one fit. Carrier curves, rotation, X/Y and timing unchanged.','samples':correction,'target_floor_m':.001}
(H/'scene_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print('## saved shared scene with',len(variants),'accepted appearances; no new motion',flush=True)
