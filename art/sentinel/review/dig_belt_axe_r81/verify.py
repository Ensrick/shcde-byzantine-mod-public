"""Reopen source/candidate; exact protected motion and evaluated gear contacts."""
import bpy, hashlib, importlib.util, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out'
sys.path.insert(0,str(H));from mount import hanging
receipt=json.loads((OUT/'build_v3_receipt.json').read_text())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
spec=importlib.util.spec_from_file_location('_axe_contact',ROOT/'art/hoplite/actions/dig_natural_arms_r38/inspect_motion_stow_reference.py')
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
def err(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
def meshes():
    return {o.name:hashlib.sha256(json.dumps({'v':[list(v.co) for v in o.data.vertices],'faces':[list(p.vertices) for p in o.data.polygons],
            'uv':[[list(v.uv) for v in l.data] for l in o.data.uv_layers],'weights':[[(o.vertex_groups[g.group].name,g.weight) for g in v.groups] for v in o.data.vertices],
            'materials':[m.name if m else None for m in o.data.materials]},sort_keys=True).encode()).hexdigest() for o in bpy.data.objects if o.type=='MESH'}
def meshpack(objects):
    verts=[];faces=[];dg=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();base=len(verts)
        verts.extend(e.matrix_world@v.co for v in m.vertices)
        faces.extend(tuple(base+i for i in t.vertices) for t in m.loop_triangles);e.to_mesh_clear()
    return {'verts':verts,'faces':faces,'tree':BVHTree.FromPolygons(verts,faces,all_triangles=True,epsilon=0)}
def belt_frame(armor):
    p=meshpack([armor])['verts'];a,b,c=[p[i] for i in receipt['anchor_triangle']];x=(b-a).normalized();n=(b-a).cross(c-a).normalized();y=n.cross(x)
    return Matrix.Translation((a+b+c)/3)@Matrix((x,y,n)).transposed().to_4x4()
def crossing(a,b):
    return sum(helper.c.triangle_pair_kind([a['verts'][k] for k in a['faces'][i]],[b['verts'][k] for k in b['faces'][j]])=='crossing' for i,j in a['tree'].overlap(b['tree']))
source=ROOT/receipt['source'];candidate=ROOT/receipt['candidate']['path']
assert sha(source)==receipt['source_sha256'] and sha(candidate)==receipt['candidate']['sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;rig=bpy.data.objects[receipt['rig']]
mesh_ref=meshes();vis={o.name:o.hide_render for o in s.objects}
actions={o.name:o.animation_data.action.name if o.animation_data and o.animation_data.action else None for o in s.objects if o.name!=receipt['axe']}
props=[o.name for o in s.objects if o.name!=receipt['axe'] and o.type in ('MESH','ARMATURE','EMPTY')]
expected=[]
for q in range(769):
    f=1+q/2;s.frame_set(math.floor(f),subframe=f%1)
    expected.append(({b.name:(rig.matrix_world@b.matrix).copy() for b in rig.pose.bones},{n:bpy.data.objects[n].matrix_world.copy() for n in props}))
bpy.ops.wm.open_mainfile(filepath=str(candidate));s=bpy.context.scene;rig=bpy.data.objects[receipt['rig']]
assert meshes()==mesh_ref and vis=={o.name:o.hide_render for o in s.objects}
assert actions=={o.name:o.animation_data.action.name if o.animation_data and o.animation_data.action else None for o in s.objects if o.name!=receipt['axe']}
axe=bpy.data.objects[receipt['axe']];armor=bpy.data.objects[receipt['armor']];rel=Matrix(receipt['rel']);pivot=Vector((0,0,receipt['loop_z']))
maximum_pose=maximum_props=maximum_mount=maximum_pivot=0.;contacts=[];local_rows=[]
other=[o for o in s.objects if o.type=='MESH' and not o.hide_render and o.visible_get() and o!=axe and not o.name.startswith('R47_Dirt')]
assert armor in other and bpy.data.objects['B3_Shovel'] in other
for q,(bones,matrices) in enumerate(expected):
    f=1+q/2;s.frame_set(math.floor(f),subframe=f%1)
    maximum_pose=max(maximum_pose,max(err(rig.matrix_world@rig.pose.bones[n].matrix,m) for n,m in bones.items()))
    maximum_props=max(maximum_props,max(err(bpy.data.objects[n].matrix_world,m) for n,m in matrices.items()))
    a=belt_frame(armor);pelvis=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation
    mount=err(axe.matrix_world,hanging(a,rel,pivot,pelvis));pe=(axe.matrix_world@pivot-a@rel@pivot).length
    maximum_mount=max(maximum_mount,mount);maximum_pivot=max(maximum_pivot,pe)
    local_rows.append({'frame':f,'mount_error':mount,'pivot_error_m':pe})
    if q%8==0 or q==768:
        pa=meshpack([axe]);hits={o.name:crossing(pa,meshpack([o])) for o in other}
        contacts.append({'frame':f,'crossings':{n:v for n,v in hits.items() if v}})
assert maximum_pose<2e-5 and maximum_props<2e-5
assert maximum_mount<2e-5 and maximum_pivot<1e-5
result={'passed_attachment':True,'baseline_red':receipt['baseline_red'],'reopened_samples':769,'bones':len(rig.pose.bones),'body_error_max':maximum_pose,
        'other_objects_error_max':maximum_props,'belt_mount_error_max':maximum_mount,'belt_pivot_error_max_m':maximum_pivot,
        'all_mesh_uv_weight_material_slot_hashes_equal':True,'visibility_equal':True,'protected_action_assignments_equal':True,
        'contacts':contacts,'contacts_sample_count':len(contacts),'contact_objects':[o.name for o in other],
        'contact_coverage':'97 actual evaluated meshes at sampled whole and intermediate action phases; triangle crossings only, not continuous freedom or containment proof.',
        'rows':local_rows,'author_approved':False,'installed':False}
(OUT/'saved_v3_checks.json').write_text(json.dumps(result,indent=2)+'\n')
assert not any(r['crossings'] for r in contacts), 'Saved candidate retains evaluated axe crossings'
print('R81_SAVED_CHECKS',maximum_pose,maximum_props,maximum_mount,maximum_pivot,'contact_samples_with_crossings',sum(bool(r['crossings']) for r in contacts),flush=True)
