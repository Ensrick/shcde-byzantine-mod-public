"""Reopened exact-body preservation and actual equipped surface samples."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *

def geom(o):
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles()
    v=[ev.matrix_world@p.co for p in me.vertices];t=[tuple(p.vertices) for p in me.loop_triangles];ev.to_mesh_clear()
    if not v or not t:return None
    return dict(v=v,t=t,lo=[min(p[i] for p in v) for i in range(3)],hi=[max(p[i] for p in v) for i in range(3)],tree=None)

def overlap(a,b):
    if a is None or b is None or any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return 0
    for x in (a,b):
        if x['tree'] is None:x['tree']=BVHTree.FromPolygons(x['v'],x['t'],all_triangles=True)
    return len(a['tree'].overlap(b['tree']))

def run(probe=False):
    from fast_surface import geom
    from mathutils import Matrix
    x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256']
    restored=json.loads((S/'hand_restore.json').read_text())
    frames=[0,18,36,54,72,90,108,126,144] if probe else [n/2 for n in range(289)]
    bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);sc=bpy.context.scene
    rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];axe=bpy.data.objects[x['axe']];loop=bpy.data.objects[x['loop']]
    props=[axe,loop];body=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o not in props and o.name!=x['suspension']]
    assert len(body)>15
    issues=[];minimum_z=100;roots=[];pose=[];cloth=[];motions=[];anchor_gap=[];normal_error=0
    for i,f in enumerate(frames):
        sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
        surfaces={o.name:geom(o) for o in body};g={o.name:geom(o) for o in props}
        for p,a in g.items():
            minimum_z=min(minimum_z,a['lo'][2])
            for n,b in surfaces.items():
                count=overlap(a,b)
                if count:issues.append(dict(frame=f,prop=p,body=n,triangle_pairs=count))
        roots.append(list(rig.matrix_world@rig.pose.bones['root'].head))
        pose.append({p.name:[list(r) for r in p.matrix] for p in rig.pose.bones})
        normal_error=max(normal_error,max(abs(a-b) for n,m in restored['left_fingers'].items() for ra,rb in zip(rig.pose.bones[n].matrix_basis,m) for a,b in zip(ra,rb)))
        garments={o.name:surfaces[o.name] for o in body if o.name.startswith('Fitted climbing cloak | ')}
        cloth.append({n:[list(v) for v in q['v']] for n,q in garments.items()})
        motions.append({n:[list(r) for r in bpy.data.objects[n].matrix_world] for n in ['Varangian_Core_sword_shield_Shield','Overnight ladder preview only']})
        suspension=geom(bpy.data.objects[x['suspension']]);center=sum((Vector(v) for v in g[loop.name]['v']),Vector())/len(g[loop.name]['v'])
        if suspension['tree'] is None:suspension['tree']=BVHTree.FromPolygons(suspension['v'],suspension['t'],all_triangles=True)
        anchor_gap.append(suspension['tree'].find_nearest(center)[3])
        if i%36==0:print('ACTUAL_AXE_CONTACT_SAMPLE',f,'issues',len(issues),flush=True)
    report=dict(candidate_sha256=x['candidate_sha256'],samples=len(frames),frames=frames,selected_body_surfaces=[o.name for o in body],issues=issues,minimum_new_gear_z_m=minimum_z,
        root_ascent_m=roots[-1][2]-roots[0][2],root_travel=[b-a for a,b in zip(roots[0],roots[-1])],
        belt_loop_center_nearest_suspension_m=[min(anchor_gap),max(anchor_gap)],ground_hidden=bpy.data.objects['Ground'].hide_render,
        limits=['Actual evaluated triangle surface intersections; no containment or continuous-time guarantee.',
                'Intentional axe/loop and belt suspension contact excluded from collision failure; suspension gap reported separately.',
                'Inherited hands/ladder contact and anatomy require visual review; no universal joint-limit certification.'])
    if not probe:
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
        bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
        maximum=0;garment_error=0;mount_error=0
        for i,f in enumerate(frames):
            sc.frame_set(math.floor(f),subframe=f%1);bpy.context.view_layer.update()
            maximum=max(maximum,max(abs(a-b) for p in rig.pose.bones if p.name not in restored['left_fingers'] for ra,rb in zip(p.matrix,pose[i][p.name]) for a,b in zip(ra,rb)))
            for n,v in cloth[i].items():
                source=geom(bpy.data.objects[n]);assert len(source['v'])==len(v)
                garment_error=max(garment_error,max((Vector(a)-Vector(b)).length for a,b in zip(source['v'],v)))
            for n,m in motions[i].items():
                mount_error=max(mount_error,max(abs(a-b) for ra,rb in zip(bpy.data.objects[n].matrix_world,m) for a,b in zip(ra,rb)))
        report.update(protected_source_bones=45,protected_source_fingers=20,restored_normal_fingers=20,normal_left_finger_basis_max_error=normal_error,protected_pose_max_error=maximum,protected_cloak_max_error_m=garment_error,protected_shield_ladder_max_matrix_error=mount_error)
        assert maximum<2e-6 and garment_error<2e-6 and mount_error<2e-6
        assert normal_error<2e-6
    record('probe.json' if probe else 'native_checks.json',report)
    print('CHECKS_RECORDED',len(issues),flush=True)
    assert not issues,issues[:12]
    assert minimum_z>0 and report['root_ascent_m']>.5 and report['ground_hidden']

if __name__=='__main__':run()
