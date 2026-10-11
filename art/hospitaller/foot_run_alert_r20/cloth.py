"""Fresh native recipe copies; preserve accepted walk and raw output."""
import json
import sys
from pathlib import Path

import bpy
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

seen={}
align_seed='--align-seed' in sys.argv
seed_probe='--seed-probe' in sys.argv
for option in ('--align-seed','--seed-probe'):
    if option in sys.argv:
        sys.argv.remove(option)
seed_rows=[]
seed_delta=None


def transform_seed(obj,role):
    global seed_delta
    if seed_delta is None:
        source=Path(sys.argv[sys.argv.index('--source')+1])
        report=json.loads(source.with_name('build.json').read_text())
        rig=bpy.data.objects['Templar']
        saved={b.name:b.matrix_basis.copy() for b in rig.pose.bones}
        current=rig.matrix_world@rig.pose.bones['mixamorig:Spine2'].matrix
        for name,values in report['source_pose'].items():
            bone=rig.pose.bones[name]
            bone.rotation_quaternion=Quaternion(values['rotation'])
            bone.location=Vector(values['location'])
            bone.scale=Vector(values['scale'])
        bpy.context.view_layer.update()
        standing=rig.matrix_world@rig.pose.bones['mixamorig:Spine2'].matrix
        for name,value in saved.items():
            rig.pose.bones[name].matrix_basis=value
        bpy.context.view_layer.update()
        seed_delta=current@standing.inverted()
        print('SEED TORSO FRAME',list(seed_delta.translation),flush=True)
    inverse=obj.matrix_world.inverted()
    for vertex in obj.data.vertices:
        vertex.co=inverse@(seed_delta@(obj.matrix_world@vertex.co))
    obj['r20_seed_frame_aligned']=True


def diagnose_seed(obj,role,cloth,report,out):
    from common import fit
    enabled=[m for m in obj.modifiers if m.show_viewport]
    for mod in enabled:
        mod.show_viewport=False
    bpy.context.view_layer.update()
    garment=fit.evaluated(obj)
    counts={name:len(fit.crossings(*garment,*fit.evaluated(bpy.data.objects[name])))
        for name in ('Foot R1 | body','Helmet')}
    for mod in enabled:
        mod.show_viewport=True
    seed_rows.append(dict(role=role,aligned=align_seed,contacts=counts,
        hard_pins=sum(any(g.group==obj.vertex_groups[cloth.settings.vertex_group_mass].index and g.weight>.99
            for g in v.groups) for v in obj.data.vertices),
        bounds=[[min(p[i] for p in garment[0]),max(p[i] for p in garment[0])] for i in range(3)]))
    print('SEED PROBE',seed_rows[-1],flush=True)


def fit_helmet_seed(obj):
    from common import fit
    helmet=BVHTree.FromPolygons(*fit.evaluated(bpy.data.objects['Helmet']),all_triangles=True)
    inverse=obj.matrix_world.inverted()
    shifts=[]
    for vertex in obj.data.vertices:
        point=obj.matrix_world@vertex.co
        nearest,normal,_,distance=helmet.find_nearest(point)
        if distance<.25 and (point-nearest).dot(normal)<.055:
            target=nearest+normal*.055
            shifts.append((target-point).length)
            vertex.co=inverse@target
    obj['r20_helmet_seed_fit_vertices']=len(shifts)
    obj['r20_helmet_seed_fit_max']=max(shifts,default=0)
    print('HELMET SEED FIT',len(shifts),max(shifts,default=0),flush=True)


def native_failure(role,frame,coords,out):
    path=out/'native_failure.json'
    path.write_text(json.dumps(dict(role=role,frame=frame,shape=list(coords.shape),
        finite=bool(__import__('numpy').isfinite(coords).all()),maximum_absolute=float(abs(coords).max())),indent=2)+'\n')

def native_progress(role,frame):
    if frame%30==0 and frame not in seen.setdefault(role,set()):
        seen[role].add(frame)
        print('NATIVE EVALUATION FRAME',role,frame,flush=True)

source=Path(__file__).resolve().parent.parent/'foot_walk_r19/cloth.py'
code=source.read_text().replace('R19','R20').replace('r19_','r20_')
marker="namespace=dict(__file__=str(source),__name__='r20_free_native_cloth',configure=configure)"
assert code.count(marker)==1
injection='''
if align_seed:
    original_configure=configure
    def configure(obj,cloth,role):
        transform_seed(obj,role)
        result=original_configure(obj,cloth,role)
        fit_helmet_seed(obj)
        return result
    before="seed_fit_max=obj['r20_seed_fit_max'],"
    assert code.count(before)==1
    code=code.replace(before,"seed_frame_aligned=True, helmet_seed_fit_vertices=obj['r20_helmet_seed_fit_vertices'], helmet_seed_fit_max=obj['r20_helmet_seed_fit_max'], "+before)
before="        with bpy.context.temp_override(object=obj, active_object=obj, point_cache=cloth.point_cache):"
after="        handler=lambda s,*args:native_progress(role,s.frame_current)\\n        bpy.app.handlers.frame_change_post.append(handler)\\n"+before
assert code.count(before)==1
code=code.replace(before,after)
before="        assert cloth.point_cache.is_baked"
assert code.count(before)==1
code=code.replace(before,"        bpy.app.handlers.frame_change_post.remove(handler)\\n"+before)
before="            states.append(coords)"
assert code.count(before)==1
code=code.replace(before,before+"\\n            if frame%30==0:\\n                print('RAW CACHE SAMPLED',role,frame,flush=True)")
before="            assert coords.shape == (len(obj.data.vertices),3) and np.isfinite(coords).all() and np.abs(coords).max() < 12"
assert code.count(before)==1
code=code.replace(before,"            if not (coords.shape == (len(obj.data.vertices),3) and np.isfinite(coords).all() and np.abs(coords).max() < 12):\\n                native_failure(role,frame,coords,a.out)\\n"+before+", (role,frame,coords.shape,float(np.abs(coords).max()))")
if seed_probe:
    begin=code.index("        print('NATIVE BAKE START'")
    end=code.index("    np.savez_compressed")
    code=code[:begin]+"        diagnose_seed(obj,role,cloth,r,a.out)\\n"+code[end:]
    code=code[:code.index("    np.savez_compressed")]+"    (a.out/'seed_probe.json').write_text(json.dumps(dict(source_sha256=sha(a.source),rows=seed_rows),indent=2)+'\\\\n')\\n"
'''
extra=',native_progress=native_progress,align_seed=align_seed,seed_probe=seed_probe,seed_rows=seed_rows,transform_seed=transform_seed,fit_helmet_seed=fit_helmet_seed,diagnose_seed=diagnose_seed,native_failure=native_failure)'
code=code.replace(marker,injection+marker[:-1]+extra)
exec(compile(code,str(source),'exec'),dict(__file__=str(source),__name__='r20_native_cloth',
    native_progress=native_progress,align_seed=align_seed,seed_probe=seed_probe,seed_rows=seed_rows,
    transform_seed=transform_seed,fit_helmet_seed=fit_helmet_seed,diagnose_seed=diagnose_seed,native_failure=native_failure))
