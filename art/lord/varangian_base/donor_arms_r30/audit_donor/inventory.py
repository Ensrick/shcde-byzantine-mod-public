"""Read actual untouched Lord and donor arm geometry; never save a scene."""
import bpy, json, sys, hashlib
from pathlib import Path
import numpy as np

repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
out=Path(sys.argv[sys.argv.index('--')+1]);out.mkdir(parents=True,exist_ok=True)
inputs={
 'Lord_R29':Path('C:/CodexArtBackups/lord-varangian/skirt_restore_r29/attachment_v1/Lord_R29_Attachment_Prototype.blend'),
 'Chinese_original':repo/'art/lord/model_edits/r14/_source/model/model.blend',
 'Chinese_textured':repo/'art/lord/model_edits/r14/_source/model/textured.blend',
 'NordWar_original':repo/'art/varangian/gear/_source/nordwar_armour/source/model/model.blend',
 'NordWar_prepared':repo/'art/varangian/gear/_source/prepared/varangian_armour.blend',
 'NordWar_Fantasy_Scale_original':repo/'art/fire_siphoner/_source/fantasy_scaled_armor/source/model/model/model.dae',
}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
before={k:sha(p) for k,p in inputs.items()}
assert before['Lord_R29']=='d94d13efdafa8a294ae486fe67ad8821f7eebb7fd699f2a7b7f6b05b7eb6896d'
def bounds(v):return [v.min(0).tolist(),v.max(0).tolist()] if len(v) else []
def mesh(o):
 co=np.array([v.co[:] for v in o.data.vertices]);world=co@np.array(o.matrix_world)[:3,:3].T+np.array(o.matrix_world)[:3,3]
 parent=list(range(len(co)))
 def root(a):
  while parent[a]!=a:parent[a]=parent[parent[a]];a=parent[a]
  return a
 for e in o.data.edges:
  a,b=e.vertices;ra,rb=root(a),root(b)
  if ra!=rb:parent[ra]=rb
 comps={}
 for i in range(len(co)):comps.setdefault(root(i),[]).append(i)
 components=[]
 for ids in comps.values():
  if len(ids)<8:continue
  ids=set(ids);fs=[p for p in o.data.polygons if p.vertices[0] in ids]
  components.append(dict(vertices=len(ids),faces=len(fs),world_bounds=bounds(world[sorted(ids)]),center=world[sorted(ids)].mean(0).tolist(),material_counts={str(i):sum(p.material_index==i for p in fs) for i in sorted({p.material_index for p in fs})}))
 names={g.index:g.name for g in o.vertex_groups};weighted={}
 for v in o.data.vertices:
  for g in v.groups:
   if g.weight>.001:weighted[names[g.group]]=weighted.get(names[g.group],0)+1
 return dict(vertices=len(co),faces=len(o.data.polygons),world_bounds=bounds(world),raw_bounds=bounds(co),world_matrix=[list(r) for r in o.matrix_world],parent=o.parent.name if o.parent else None,parent_type=o.parent_type,parent_bone=o.parent_bone,visible=not o.hide_render,materials=[m.name if m else None for m in o.data.materials],vertex_groups=weighted,modifiers=[dict(name=m.name,type=m.type,target=m.object.name if m.type=='ARMATURE' and m.object else None,enabled=m.show_viewport) for m in o.modifiers],components=sorted(components,key=lambda c:c['vertices'],reverse=True))
reports={}
for key,path in inputs.items():
 if path.suffix=='.dae':
  bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.wm.collada_import(filepath=str(path))
 else:bpy.ops.wm.open_mainfile(filepath=str(path))
 if key=='Lord_R29':bpy.context.scene.frame_set(240);bpy.context.view_layer.update()
 selected=[o for o in bpy.data.objects if o.type=='MESH' and (key!='Lord_R29' or any(s in o.name for s in ['Arm','arm','Sleeve','Body','Lamellar','Belt','Cushion','Mace']))]
 reports[key]=dict(path=str(path),sha256=before[key],rigs=[dict(name=o.name,bones=len(o.data.bones),world_matrix=[list(r) for r in o.matrix_world],parent=o.parent.name if o.parent else None) for o in bpy.data.objects if o.type=='ARMATURE'],actions=[a.name for a in bpy.data.actions],meshes={o.name:mesh(o) for o in selected})
 print('## Donor inventory',key,'rigs',len(reports[key]['rigs']),'meshes',[(n,m['vertices']) for n,m in reports[key]['meshes'].items()],flush=True)
assert before=={k:sha(p) for k,p in inputs.items()},'Read-only asset file changed'
(out/'native_inventory.json').write_text(json.dumps(dict(status='READ-ONLY DONOR GEOMETRY INVENTORY',scope='Actual original/current Blender mesh regions and rest world bounds. No skin/body changes, no scene save.',inputs=reports),indent=2),encoding='utf-8')
print('## All six source file hashes unchanged',flush=True)
