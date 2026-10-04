"""Export reusable body phases and their actual evaluated FK/rest contract.

Run headless with the ORIGINAL 65-bone shared body scene; never import builders.
The phase JSON also carries its shovel/soil tracks when present.
"""
import bpy,json,sys,argparse,hashlib
from pathlib import Path
from mathutils import Quaternion,Vector
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[1]
sys.path[:0]=[str(REPO/'art/hoplite/actions')];sys.dont_write_bytecode=True
import b1_common as b1,b2_common as b2,b3_common
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--action',required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--id',required=True);args=p.parse_args(sys.argv[sys.argv.index('--')+1:])
d=json.loads(args.source.read_text());a=d['actions'][args.action];ctx=b1.Ctx();ctx.detach()
assert len(ctx.rig.pose.bones)==65,'Export from the original shared-body FK rig'
rests={n:{'parent':b.parent.name if b.parent else None,'matrix':[list(r) for r in b.matrix_local],'length':b.length,'use_inherit_rotation':b.use_inherit_rotation,'inherit_scale':b.inherit_scale,'use_local_location':b.use_local_location} for n,b in ctx.rig.data.bones.items()}
observed=[]
for i,f in enumerate(a['frames']):
 pose={n:(Quaternion(a['rotation_quaternion'][n][i]),Vector(a.get('location',{}).get(n,[[0,0,0]]*len(a['frames']))[i])) for n in b1.BODY}
 b1.apply_pose(ctx,pose);observed.append({n:[list(r) for r in ctx.rig.pose.bones[n].matrix] for n in b1.BODY})
record={'schema':'shared_human_phase_bank/1','id':args.id,'source':str(args.source.resolve()),'source_sha256':hashlib.sha256(args.source.read_bytes()).hexdigest(),'source_action':args.action,'source_scene':bpy.data.filepath,'source_scene_sha256':hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),'rig_rest':rests,'body_bones':list(b1.BODY),'phase_bank':a,'evaluated_armature_matrices':observed,'equipment_tracks':{k:d['meta'][k] for k in ('objects_armature_space_4x4_row_major','visible','shovel','shared_attachment','left_digit_pose_wxyz_per_phase','grip_stations_m_from_handle_top','tool_fit','soil_flight','right_wrist_fit') if k in d['meta']},'equipment_policy':'Shared body motion is exact on matching rests. Fit each unit shield/tool to its kit; preserve target fingers unless explicit grip adapter is selected. Source props are separate tracks, never omit them in equipped dig playback.','status':'candidate_review_pending' if args.id.startswith('dig_r') else 'installed_source_motion; source body/appearance QA is separate'}
args.out.parent.mkdir(parents=True,exist_ok=True);args.out.write_text(json.dumps(record,indent=1)+'\n');print('SHARED_BANK',args.id,len(a['frames']),len(rests),flush=True)
