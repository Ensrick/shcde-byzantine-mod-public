"""Inspect the approved Icon Bearer cut against the actual Varangian rig."""
import argparse, bpy, hashlib, json, sys
from pathlib import Path
ROOT=Path(__file__).absolute().parents[4]
OUT=ROOT/'art/varangian/review/sword_horizontal_r1'
args=argparse.ArgumentParser();args.add_argument('--donor',required=True)
opt=args.parse_args(sys.argv[sys.argv.index('--')+1:])
source=ROOT/'art/varangian/review/sword_backswing_r4/Varangian_Sword_Backswing_R4.blend'
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(source)=='707b84f5308e1f185429ed7f2dfbbb414fd630c16aba7a010019fb3c0739a045'
bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
rest={b.name:b.matrix_local.copy() for b in rig.data.bones}
parents={b.name:b.parent.name if b.parent else None for b in rig.data.bones}
donor=Path(opt.donor)
assert sha(donor)=='8bd16e62ba120ec6c61fb2118fc8d3b14308f9ba34b4b79208588dc383032d53'
bpy.ops.wm.open_mainfile(filepath=str(donor),load_ui=False)
rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];sc=bpy.context.scene
for o in sc.objects:
    if o.type=='MESH':o.hide_viewport=True
errors={n:max(abs(x-y) for a,b in zip(m,rig.data.bones[n].matrix_local) for x,y in zip(a,b)) for n,m in rest.items()}
parent_errors=[n for n,p in parents.items() if (rig.data.bones[n].parent.name if rig.data.bones[n].parent else None)!=p]
rows=[]
for f in (61,90,103,117,126,136,161,205,325):
    sc.frame_set(f);bpy.context.view_layer.update()
    rows.append({'frame':f,'bones':{n:[list(r) for r in rig.pose.bones[n].matrix] for n in rest}})
report={'donor_sha256':sha(donor),'donor_action':rig.animation_data.action.name,'fps':sc.render.fps,'frames':[sc.frame_start,sc.frame_end],
    'rest_matrix_max_error':max(errors.values()),'parent_errors':parent_errors,'target_bones':len(rest),'donor_bones':len(rig.data.bones),
    'constraints':{n:[c.type for c in rig.pose.bones[n].constraints] for n in rest if rig.pose.bones[n].constraints},
    'rig_world':[list(r) for r in rig.matrix_world],'rows':rows,'source_meshes_hidden_for_pose_only_inspection':True}
(OUT/'donor_inventory.json').write_text(json.dumps(report,indent=2))
print('DONOR',json.dumps({k:v for k,v in report.items() if k not in ('rows','constraints','rig_world')}),flush=True)
