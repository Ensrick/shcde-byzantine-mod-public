"""Narrow upper-attachment skin prototype: no skirt scaling or leg-weight cap."""
import bpy,sys,json,hashlib
from pathlib import Path
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
sys.path.insert(0,str(Path(__file__).parent));from protected_skirt import snapshot,check_skirt,digest
from evidence import write_evidence
source=Path(bpy.data.filepath);o=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];original=snapshot(o);check_skirt(o,original)
allowed=[i for i,p in enumerate(original['co']) if p[2]>.80];o.data=o.data.copy()
for v,w in zip(o.data.vertices,original['weights']):
 t=max(0,min(1,(v.co.z-.80)/.07));t=t*t*(3-2*t)
 if t==0:continue
 for g in o.vertex_groups:g.remove([v.index])
 nw={n:x*(1-t) for n,x in w.items()};nw['spine_01']=nw.get('spine_01',0)+t
 for n,x in nw.items():
  if x>0:o.vertex_groups[n].add([v.index],x,'REPLACE')
result=check_skirt(o,original,allowed)
o['R29_ATTACHMENT_PROFILE']='Original geometry/leg skin <=0.80m; upper attachment-only blend 0.80-0.87m; no shrink or thigh cap'
bpy.context.scene.frame_set(240);bpy.context.view_layer.update();candidate=out/'Lord_R29_Attachment_Prototype.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
write_evidence(out/'attachment.json',dict(status='PROTOTYPE; VISUAL/COMPLETE MOTION REVIEW REQUIRED',candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),original_skirt_state_sha256=digest(original),allowed_weight_ids=allowed,profile=[.80,.87],shape_scale=[1,1,1],lower_leg_weight_cap=None,guard=result,scope='Upper skin attachment only. All original skirt raw geometry/UV/topology/materials and lower panel weights preserved exactly. The transition overlaps the hidden lower padded waist region; visual proof must decide whether it preserves full skirt movement and solves visible seam escape, not blanket intersection counts.'))
print('## R29 narrow attachment prototype',json.dumps(result),flush=True)
