"""Small native lean/centering and loop measurements; no visual verdict."""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from fast_surface import geom
x=json.loads((S/'manifest.json').read_text());bpy.ops.wm.open_mainfile(filepath=x['candidate'],load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
lean=bpy.data.objects['Overnight ladder lean 30 degrees'];angle=math.degrees((lean.matrix_world.to_3x3()@Vector((0,0,1))).angle(Vector((0,0,1))))
rows=[];ends={};roots={};base={}
for f in [0,1,36,72,108,143,144]:
    sc.frame_set(f);bpy.context.view_layer.update();ladder=geom(bpy.data.objects['Overnight ladder preview only']);root=rig.matrix_world@rig.pose.bones['root'].head
    rows.append(dict(frame=f,root_lateral_offset_from_ladder_center_m=float(root.x-(ladder['lo'][0]+ladder['hi'][0])/2)))
    roots[f]=root.copy();ends[f]={o.name:geom(o)['v'] for o in sc.objects if o.name.startswith('Fitted climbing cloak | ') and not o.hide_render}
    base[f]={o.name:[o.matrix_world@p.co for p in o.data.shape_keys.key_blocks[f'Native cloth {f:03}'].data] for o in sc.objects if o.name.startswith('Fitted climbing cloak | ') and not o.hide_render}
travel=roots[144]-roots[0];loops={}
for n in ends[0]:
    pos=max((Vector(b)-Vector(a)-travel).length for a,b in zip(ends[0][n],ends[144][n]))
    vel=max(((Vector(d)-Vector(c))-(Vector(b)-Vector(a))).length for a,b,c,d in zip(ends[0][n],ends[1][n],ends[143][n],ends[144][n]))
    loops[n]=dict(position_error_m=pos,velocity_error_m_per_frame=vel)
base_loops={}
for n in base[0]:
    pos=max((d-a-travel).length for a,d in zip(base[0][n],base[144][n]))
    vel=max(((d-c)-(b-a)).length for a,b,c,d in zip(base[0][n],base[1][n],base[143][n],base[144][n]))
    base_loops[n]=dict(position_error_m=pos,velocity_error_m_per_frame=vel)
ground_hidden=bpy.data.objects['Ground'].hide_render
# Verify the additional rendered-shell velocity diagnostic against the immutable source.
bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False);sc=bpy.context.scene
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;source_ends={}
for f in [0,1,143,144]:
    sc.frame_set(f);bpy.context.view_layer.update()
    source_ends[f]={n:geom(bpy.data.objects[n])['v'] for n in loops}
source_vel={n:max(((Vector(d)-Vector(c))-(Vector(b)-Vector(a))).length for a,b,c,d in zip(source_ends[0][n],source_ends[1][n],source_ends[143][n],source_ends[144][n])) for n in loops}
source_error=max(abs(source_vel[n]-loops[n]['velocity_error_m_per_frame']) for n in loops)
record('metrics.json',dict(candidate_sha256=x['candidate_sha256'],lean_from_vertical_deg=angle,root_travel=list(travel),root_centers=rows,cloak_root_normalized_endpoint_metrics=loops,native_base_endpoint_metrics=base_loops,original_source_rendered_shell_velocity_m_per_frame=source_vel,source_shell_velocity_difference=source_error,rendered_shell_velocity_2mm_diagnostic_pass=all(q['velocity_error_m_per_frame']<.002 for q in loops.values()),ground_hidden=ground_hidden,limits='Seven root/centering samples, four base/shell endpoint samples. Native base2mm position/velocity and shell2mm position gates retained. Mantle rendered-shell velocity2.641mm/frame exceeds added2mm diagnostic and matches approved source exactly; disclosed inherited limitation, no cloak edit. No palm/sole grip or continuous physics certificate.'))
assert abs(angle-30)<.01 and all(abs(q['root_lateral_offset_from_ladder_center_m'])<.01 for q in rows)
assert all(q['position_error_m']<.002 for q in loops.values())
assert all(q['position_error_m']<.002 and q['velocity_error_m_per_frame']<.002 for q in base_loops.values())
assert source_error<2e-6
print('LEAN_CENTER_LOOP_CHECKED',angle,flush=True)
