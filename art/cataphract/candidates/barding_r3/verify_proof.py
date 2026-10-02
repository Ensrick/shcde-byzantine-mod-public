"""Reopen the saved fit and verify the actual stored model, not only labels."""
import bpy,json,hashlib,numpy as np
from pathlib import Path
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/barding_r3'
path=OUT/'_work/cataphract_full_barding_R3_PROOF.blend'
assert Path(bpy.data.filepath).resolve()==path.resolve()
checks=json.loads((OUT/'attachment_checks.json').read_text())
shape=json.loads((OUT/'shape_report.json').read_text())
count=0
for name,wanted in checks['protected_geometry_sha256'].items():
 ob=bpy.data.objects[name]
 actual=hashlib.sha256(np.array([list(v.co) for v in ob.data.vertices],dtype=np.float64).tobytes()).hexdigest()
 assert actual==wanted,name;count+=1
horse=bpy.data.objects['Kenchoo_Body_CC0_Gaits_PROOF']
rig=next(m.object for m in horse.modifiers if m.type=='ARMATURE')
report={}
for kind,name in [('body','Cataphract_R3_Full_Croup_Flanks_Tail_Split'),('neck','Cataphract_R3_Full_Neck_Scale_Hood'),('head','Cataphract_R3_Fitted_Brow_Nose_Cheek_Armor')]:
 ob=bpy.data.objects[name];assert not ob.hide_render
 assert ob.parent==rig
 assert next(m.object for m in ob.modifiers if m.type=='ARMATURE')==rig
 assert len(ob.data.vertices)==shape[kind]['vertices'] and len(ob.data.polygons)==shape[kind]['quads']
 # Connectedness is measured only on used faces. Intentional saddle/eye cuts
 # leave unused sampling points that are not physical loose pieces.
 used={v for f in ob.data.polygons for v in f.vertices};adj={v:set() for v in used}
 for f in ob.data.polygons:
  for a,b in zip(f.vertices,list(f.vertices[1:])+[f.vertices[0]]):adj[a].add(b);adj[b].add(a)
 visited=set();components=0
 for first in used:
  if first in visited:continue
  components+=1;stack=[first];visited.add(first)
  while stack:
   for other in adj[stack.pop()]:
    if other not in visited:visited.add(other);stack.append(other)
 assert components==1,(kind,components)
 report[kind]={'used_vertices':len(used),'connected_surface_components':components,'materials':[m.name for m in ob.data.materials],
               'modifiers':[(m.name,m.type) for m in ob.modifiers]}
 for group in {'body':['Tail_parting_edges','Full_upper_barding','Free_lower_hem'],
               'neck':['Jaw_and_face_mask_boundary'],'head':['Eye_opening_edges']}[kind]:
  idx=ob.vertex_groups[group].index
  amount=sum(any(g.group==idx and g.weight>0 for g in v.groups) for v in ob.data.vertices)
  assert amount>0,(kind,group);report[kind][group]=amount
assert shape['source_tail_component_vertices']==382
assert shape['source_neck_component_vertices']==413
summary={'reopened_proof':str(path.relative_to(R)),'proof_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
         'protected_source_meshes_checked':count,'saved_parts':report,'author_review':'pending',
         'coverage':'saved first mace idle pose; live checks cover twelve idle samples; other actions untested'}
(OUT/'saved_proof_checks.json').write_text(json.dumps(summary,indent=2));print('## saved proof checks',summary,flush=True)
