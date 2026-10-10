"""Read-only inventory for exact whole-action reuse; no pose/channel authoring."""
import bpy,json,hashlib,sys
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=True)
s=bpy.context.scene;r=bpy.data.objects['Shared_Humanoid_CC0_Rig'];s.frame_set(s.frame_start);bpy.context.view_layer.update()
def bindings(ob):
 a=ob.animation_data
 return dict(action=a.action.name if a and a.action else None,slot=a.action_slot.identifier if a and a.action_slot else None,nla=[t.name for t in a.nla_tracks] if a else [])
constraints={b.name:[(c.name,c.type,c.mute,c.influence) for c in b.constraints] for b in r.pose.bones if b.constraints}
report=dict(source=bpy.data.filepath,sha256=cp.sha_file(Path(bpy.data.filepath)),range=[s.frame_start,s.frame_end],fps=s.render.fps,bindings={o.name:bindings(o) for o in bpy.data.objects if o.animation_data},rest_hash=cp.digest([(b.name,list(b.head_local),list(b.tail_local),list(map(list,b.matrix_local))) for b in r.data.bones]),constraints=constraints,actions={a.name:dict(range=list(a.frame_range),slots=[x.identifier for x in a.slots],hash=cp.digest([(f.data_path,f.array_index,[(list(k.co),k.interpolation) for k in f.keyframe_points]) for f in cp.action_curves(a)])) for a in bpy.data.actions},visible=[o.name for o in s.objects if o.type=='MESH' and not o.hide_render])
(out/(Path(bpy.data.filepath).stem+'.json')).write_text(json.dumps(report,indent=2));print('## R19 inventory',report['source'],report['range'],report['fps'],report['bindings'].get(r.name),flush=True)
