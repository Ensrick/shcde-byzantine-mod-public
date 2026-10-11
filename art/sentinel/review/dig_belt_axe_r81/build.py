"""Bind only the belt axe to the actual approved cuirass belt triangle."""
import bpy, hashlib, importlib.util, json, math, sys
from pathlib import Path
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';OUT.mkdir(exist_ok=True)
sys.path.insert(0,str(H));from mount import hanging
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
case=json.loads((H/'case.json').read_text());source=ROOT/case['source'];assert sha(source)==case['source_sha256']
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
axe=bpy.data.objects['Sentinel_Belt_Axe'];armor=bpy.data.objects['Byzantine_Quilted_Cuirass']
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene.frame_set(1)
anchor_path=OUT/'alternate_belt_fit.json'
fit=json.loads(anchor_path.read_text())['best'];assert fit and fit['failed_phases']==0 and fit['twist_deg']==0
anchor=fit['anchor'];tri=anchor['anchor_triangle'];rel=Matrix(anchor['rel'])
assert len(armor.data.vertices)==anchor['cuirass_vertex_count']
assert all((armor.data.vertices[i].co-Vector(p)).length<1e-5 for i,p in zip(tri,anchor['anchor_rest_object_space']))
def meshpack(objects):
    verts=[];faces=[];dg=bpy.context.evaluated_depsgraph_get()
    for o in objects:
        e=o.evaluated_get(dg);m=e.to_mesh();m.calc_loop_triangles();base=len(verts)
        verts.extend(e.matrix_world@v.co for v in m.vertices)
        faces.extend(tuple(base+i for i in t.vertices) for t in m.loop_triangles);e.to_mesh_clear()
    return {'verts':verts,'faces':faces,'tree':BVHTree.FromPolygons(verts,faces,all_triangles=True)}
def belt_frame():
    p=meshpack([armor])['verts'];a,b,c=[p[i] for i in tri];x=(b-a).normalized();n=(b-a).cross(c-a).normalized();y=n.cross(x)
    return Matrix.Translation((a+b+c)/3)@Matrix((x,y,n)).transposed().to_4x4()
def err(a,b):return max(abs(a[i][j]-b[i][j]) for i in range(4) for j in range(4))
samples=[];base_world=[]
for q in range(769):
    f=1+q/2;scene.frame_set(math.floor(f),subframe=f%1);a=belt_frame()
    samples.append({'frame':f,'mount_matrix_error':err(a.inverted()@axe.matrix_world,rel),
                    'belt_pivot_error_m':(axe.matrix_world@Vector((0,0,anchor['loop_z']))-a@rel@Vector((0,0,anchor['loop_z']))).length})
    base_world.append(axe.matrix_world.copy())
red={'maximum_pivot_error_m':max(r['belt_pivot_error_m'] for r in samples),
     'maximum_mount_matrix_error':max(r['mount_matrix_error'] for r in samples),
     'maximum_world_movement_m':max((m.translation-base_world[0].translation).length for m in base_world),'rows':samples}
assert red['maximum_pivot_error_m']>.05 and red['maximum_world_movement_m']<1e-6
(OUT/'baseline_red_v3.json').write_text(json.dumps(red,indent=2)+'\n')
axe.animation_data_clear();axe.parent=None;axe.rotation_mode='QUATERNION';prior=None
for f in range(1,386):
    scene.frame_set(f)
    pelvis=(rig.matrix_world@rig.pose.bones['pelvis'].matrix).translation
    axe.matrix_world=hanging(belt_frame(),rel,Vector((0,0,anchor['loop_z'])),pelvis)
    if prior and axe.rotation_quaternion.dot(prior)<0:axe.rotation_quaternion.negate()
    prior=axe.rotation_quaternion.copy()
    for path in ('location','rotation_quaternion','scale'):axe.keyframe_insert(path,frame=f)
for fc in axe.animation_data.action.fcurves:
    for k in fc.keyframe_points:k.interpolation='LINEAR'
scene.frame_set(1);dest=OUT/'Sentinel_Dig_Belt_Axe_R81_v3.blend';assert not dest.exists()
bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
record={'source':case['source'],'source_sha256':sha(source),'candidate':{'path':dest.relative_to(ROOT).as_posix(),'sha256':sha(dest)},
        'axe':axe.name,'rig':rig.name,'anchor_reference':{'path':anchor_path.relative_to(ROOT).as_posix(),'sha256':sha(anchor_path)},
        'armor':armor.name,'anchor_triangle':tri,'rel':anchor['rel'],'loop_z':anchor['loop_z'],
        'baseline_red':{'max_pivot_error_m':red['maximum_pivot_error_m'],'max_world_movement_m':red['maximum_world_movement_m']},
        'hanging_mount':{'pivot_preserved':True,'downward_outward_lean_deg':12},'author_approved':False,'installed':False}
(OUT/'build_v3_receipt.json').write_text(json.dumps(record,indent=2)+'\n');assert sha(source)==case['source_sha256']
print('R81_BASELINE_RED',record['baseline_red'],'CANDIDATE_SAVED',sha(dest),flush=True)
