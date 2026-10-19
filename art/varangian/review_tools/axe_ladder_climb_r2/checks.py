"""Actual equipped half-frame surfaces, exact source replay and carry direction."""
import bpy,sys,json,math,numpy as np
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from carry import AXE,LOOP,SUSP,RIG,frame
from geometry import geom,overlap

def direction():
    rig=bpy.data.objects[RIG];axe=bpy.data.objects[AXE];body=frame(rig);inv=body.inverted();rotation=body.to_3x3().inverted()
    blade=(rotation@(axe.matrix_world.to_3x3()@Vector((0,1,0)))).normalized()
    neck=inv@(axe.matrix_world@Vector((0,0,.47)))
    head=[inv@(axe.matrix_world@v.co) for v in axe.data.vertices if v.co.z>.48]
    assert len(head)>100
    return dict(neck_body_x_m=float(neck.x),blade_forward_dot=float(blade.dot(Vector((0,-1,0)))),blade_lateral_component=float(abs(blade.x)),head_lateral_span_m=float(max(p.x for p in head)-min(p.x for p in head)),head_points=len(head))

def run(probe=False):
    x=json.loads((S/'manifest.json').read_text());assert sha(x['candidate'])==x['candidate_sha256'] and sha(SOURCE)==SOURCE_SHA
    bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG]
    frames=list(range(0,145,9)) if probe else [i/2 for i in range(289)]
    props=[bpy.data.objects[n] for n in [AXE,LOOP,SUSP]]
    body=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o not in props];assert len(body)>15
    issues=[];poses=[];clothes=[];mounts=[];roots=[];dirs=[];minimum=100
    for i,f in enumerate(frames):
        sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
        surfaces={o.name:geom(o) for o in body}
        for o in props:
            a=geom(o);minimum=min(minimum,float(a['lo'][2]))
            for n,b in surfaces.items():
                count=overlap(a,b)
                if count:issues.append(dict(frame=f,prop=o.name,body=n,triangle_pairs=count))
        poses.append(np.array([p.matrix for p in rig.pose.bones]));dirs.append(direction());roots.append(list(rig.matrix_world@rig.pose.bones['root'].head))
        clothes.append({n:q['v'] for n,q in surfaces.items() if n.startswith('Fitted climbing cloak | ')})
        mounts.append({n:np.array(bpy.data.objects[n].matrix_world) for n in ['Varangian_Core_sword_shield_Shield','Overnight ladder preview only']})
        if i%36==0:print('RIGHT_AXE_SAMPLE',f,'contacts',len(issues),flush=True)
    result=dict(candidate_sha256=x['candidate_sha256'],samples=len(frames),frames=frames,issues=issues,minimum_gear_height_m=minimum,
        direction=dirs,body_surfaces=[o.name for o in body],root_ascent_m=roots[-1][2]-roots[0][2],ground_hidden=bpy.data.objects['Ground'].hide_render,
        limits=['Actual evaluated surfaces, not containment or continuous-time clearance.','Axe/loop/suspension mutual contact is intentional; all three are checked against body/cloth/ladder.','Source anatomy, palm/sole/rung and fitted-cloth limits retained; no fresh body/cloth solver.'])
    if not probe:
        bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects[RIG];sc.frame_set(0);bpy.context.view_layer.update()
        old=direction();error=cloth_error=mount_error=0
        for i,f in enumerate(frames):
            sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
            error=max(error,float(np.max(np.abs(np.array([p.matrix for p in rig.pose.bones])-poses[i]))))
            for n,v in clothes[i].items():
                q=geom(bpy.data.objects[n]);assert v.shape==q['v'].shape;cloth_error=max(cloth_error,float(np.max(np.abs(v-q['v']))))
            for n,m in mounts[i].items():mount_error=max(mount_error,float(np.max(np.abs(np.array(bpy.data.objects[n].matrix_world)-m))))
        result.update(protected_bones=65,protected_original_fingers=40,pose_max_error=error,cloth_coordinate_max_error_m=cloth_error,shield_ladder_matrix_max_error=mount_error,
                      old_carry_regression=old,new_carry_right=all(q['neck_body_x_m']<-.15 for q in dirs),new_blade_forward=all(q['blade_forward_dot']>.999 and q['blade_lateral_component']<.001 for q in dirs))
        assert error<2e-6 and cloth_error<2e-6 and mount_error<2e-6
        assert old['neck_body_x_m']>0 and old['head_lateral_span_m']>dirs[0]['head_lateral_span_m']*2
    record('probe.json' if probe else 'native_checks.json',result)
    assert not issues,issues[:15]
    assert minimum>0 and all(q['neck_body_x_m']<-.15 and q['blade_forward_dot']>.999 for q in dirs)
    print('RIGHT_FORWARD_CARRY_CHECKED',len(frames),flush=True)

if __name__=='__main__':run()
