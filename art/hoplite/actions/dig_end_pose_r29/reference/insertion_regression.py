"""Read native blade penetration in one saved pose; never author or save it."""
import argparse
import hashlib
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Matrix, Vector

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[4]

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',type=Path,required=True)
    args=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
    source=Path(bpy.data.filepath).resolve()
    key=json.loads((REPO/'art/hoplite/review/dig_motion_r21/protected_baseline_key.json').read_text())
    obj=bpy.data.objects['B3_Shovel'];T=obj.matrix_world
    tip=T@Vector((0,0,1.3));axis=T.to_3x3().normalized().col[2]
    original=Matrix(key['shovel']);start=original@Vector((0,0,1.3))
    delta=tip-start;parallel=delta.dot(axis);transverse=(delta-axis*parallel).length
    reference_path=HERE/'native_contact_geometry.json'
    reference=json.loads(reference_path.read_text())
    contact_T=Matrix(reference['R28_C']['shovel_world'])
    contact_tip=contact_T@Vector((0,0,1.3))
    entry_delta=tip-contact_tip
    entry_parallel=entry_delta.dot(axis)
    entry_transverse=(entry_delta-axis*entry_parallel).length
    q=contact_T.to_quaternion().rotation_difference(T.to_quaternion()).normalized()
    entry_rotation=math.degrees(2*math.atan2(Vector((q.x,q.y,q.z)).length,abs(q.w)))
    # Native shovel blade is the terminal 28cm; source geometry is unchanged.
    blade=[T@v.co for v in obj.data.vertices if v.co.z>=1.02-1e-5]
    if not blade:raise ValueError('Native blade selection is empty')
    depth=-tip.z
    row={'scene':source.relative_to(REPO).as_posix(),
         'scene_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
         'inspection_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'ground_plane_z_m':0.0,'nominal_tip_world_m':list(tip),'nominal_tip_depth_m':depth,
         'actual_blade_min_z_m':min(p.z for p in blade),'actual_blade_max_z_m':max(p.z for p in blade),
         'selected_blade_vertices':len(blade),'blade_vertices_below_ground':sum(p.z<-1e-5 for p in blade),
         'protected_start_tip_world_m':list(start),'start_to_finish_delta_m':list(delta),
         'chord_along_final_shaft_m':parallel,'chord_transverse_to_final_shaft_m':transverse,
         'chord_to_final_shaft_angle_deg':math.degrees(delta.angle(axis)),
         'native_contact_reference_sha256':hashlib.sha256(reference_path.read_bytes()).hexdigest(),
         'contact_tip_world_m':list(contact_tip),'contact_to_finish_delta_m':list(entry_delta),
         'contact_to_finish_along_shaft_m':entry_parallel,
         'contact_to_finish_transverse_m':entry_transverse,
         'contact_to_finish_tool_rotation_deg':entry_rotation,
         'shaft_directed_entry_geometry_passed':entry_parallel>=.10 and entry_transverse<=2e-5 and entry_rotation<=.02,
         'penetration_gate_passed':depth>=.075 and min(p.z for p in blade)<=-.075 and max(p.z for p in blade)>0,
         'scope':'One static finish. Native blade crosses z=0 soil plane; the chord is measured, not an authored or certified motion path.',
         'scene_saved':False,'author_approved':False}
    row['static_insertion_contract_passed']=row['penetration_gate_passed'] and row['shaft_directed_entry_geometry_passed']
    args.out.parent.mkdir(parents=True,exist_ok=True)
    if args.out.exists():raise ValueError('Preserve the earlier measurement')
    args.out.write_text(json.dumps(row,indent=2)+'\n',encoding='utf-8',newline='\n')
    print('R29_INSERTION_REGRESSION',json.dumps(row),flush=True)

if __name__=='__main__':main()
