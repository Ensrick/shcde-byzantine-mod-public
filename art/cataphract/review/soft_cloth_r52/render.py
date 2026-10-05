"""Actual longer soft cloth loop on the protected R51 animated assembly."""
import bpy,json,numpy as np,sys,hashlib
from pathlib import Path
from mathutils import Vector
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/soft_cloth_r52')
baseline='--baseline' in sys.argv
case=json.loads((H/'case.json').read_text(encoding='utf-8'));src=case['source']
assert hashlib.sha256(Path(src['scene']).read_bytes()).hexdigest()==src['sha256']
bpy.ops.wm.open_mainfile(filepath=src['scene'])
sys.path[:0]=[str(R/'art/tools'),str(R/'art/cataphract/candidates/right_arm_guard_r1')]
import gear_kit as gk,safe_pose
cache=np.load(W/'cloth_loop.npz');settings=json.loads((H/'physics_settings.json').read_text(encoding='utf-8'))
scene=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];horse=bpy.data.objects['AnimalArmature']
setup=json.loads(rig['cataphract_arm_guard_setup']);cam=scene.camera
objects={n:bpy.data.objects[settings['garments'][n]['output_object']] for n in cache.files}
def protected_mesh_state():
    state={}
    for ob in scene.objects:
        if ob.type!='MESH' or ob in objects.values():continue
        coords=np.array([tuple(v.co) for v in ob.data.vertices],dtype=np.float32)
        uv=np.array([tuple(v.uv) for layer in ob.data.uv_layers for v in layer.data],dtype=np.float32)
        state[ob.name]={'vertices':len(coords),'faces':len(ob.data.polygons),
            'geometry_sha256':hashlib.sha256(coords.tobytes()).hexdigest(),
            'uv_sha256':hashlib.sha256(uv.tobytes()).hexdigest(),
            'materials':[s.material.name if s.material else None for s in ob.material_slots]}
    return state
protected_before=protected_mesh_state()
originals={n:{'materials':[s.material.name if s.material else None for s in ob.material_slots],
              'uv_names':[uv.name for uv in ob.data.uv_layers],
              'polygons':len(ob.data.polygons)} for n,ob in objects.items()}
for name,ob in ([] if baseline else objects.items()):
    ob.shape_key_clear();ob.data.vertices.foreach_set('co',cache[name][0].ravel());ob.data.update()
    assert ob.parent is None and np.max(np.abs(np.array(ob.matrix_world)-np.eye(4)))<1e-9
    ob.shape_key_add(name='Basis')
    for phase in range(129):
        key=ob.shape_key_add(name=f'R52_Soft_Physics_{phase:03d}');key.data.foreach_set('co',cache[name][phase].ravel())
        for f,value in sorted({0:0.,128:0.,max(0,phase-1):0.,min(128,phase+1):0.,phase:1.}.items()):
            key.value=value;key.keyframe_insert('value',frame=f)
        key.value=0
    for fc in ob.data.shape_keys.animation_data.action.fcurves:
        for kp in fc.keyframe_points:kp.interpolation='LINEAR'
        fc.modifiers.new('CYCLES')
scene.render.fps=40;scene.frame_start=0;scene.frame_end=127
checks=[];guards=[]
q=cache['Cataphract_Plume'];plume_target=(q.max(axis=(0,1))+q.min(axis=(0,1)))*.5;plume_target[2]-=.06
for phase in range(129):
    scene.frame_set(phase);bpy.context.view_layer.update();guards.append(safe_pose.require_safe(rig,setup))
    if phase==128 or phase%2 or (baseline and phase>=32):continue
    for view in ['cape','plume']:
        before={o.name:{b.name:b.matrix.copy() for b in o.pose.bones} for o in [rig,horse]}
        target=Vector((0,.20,1.82)) if view=='cape' else Vector(plume_target)
        direction=(.50,-.85,-.14) if view=='cape' else (1,0,-.12)
        gk.aim_camera(cam,target,direction,2.05 if view=='cape' else .82)
        out=W/('baseline_frames' if baseline else 'frames')/view;out.mkdir(parents=True,exist_ok=True)
        gk.render_png(cam,out/f'p{phase:03d}.png',(640,640));bpy.context.view_layer.update()
        drift=max(max(abs(o.pose.bones[n].matrix[i][j]-m[i][j]) for i in range(4) for j in range(4)) for o in [rig,horse] for n,m in before[o.name].items())
        assert drift<2e-6;checks.append({'phase':phase,'view':view,'pose_drift':drift})
    print('## R52 complete soft cloth review',phase+2,'of 128',flush=True)
for name,ob in objects.items():
    assert [s.material.name if s.material else None for s in ob.material_slots]==originals[name]['materials']
    assert [uv.name for uv in ob.data.uv_layers]==originals[name]['uv_names']
    assert len(ob.data.polygons)==originals[name]['polygons']
assert protected_mesh_state()==protected_before,'Unrelated mesh/material geometry changed'
if baseline:
    print('## R52 protected baseline rendered at matching cameras',flush=True)
    sys.exit(0)
scene.frame_set(0);bpy.context.preferences.filepaths.save_version=0
path=W/'Cataphract_Soft_Cloth_R52_Preview.blend';bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
receipt={'status':'PROPOSED; flexible cloth preview, no game install','scene':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
         'fps':40,'period_frames':128,'preview_fps':20,'production_render_checks':checks,'native_guard_checks':guards,
         'cloth_material_uv_topology_preserved':originals,'source':src,'cache_sha256':hashlib.sha256((W/'cloth_loop.npz').read_bytes()).hexdigest()}
receipt['protected_meshes_unchanged']=protected_before
(H/'preview_scene.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
print('## R52 saved preview',str(path),flush=True)
