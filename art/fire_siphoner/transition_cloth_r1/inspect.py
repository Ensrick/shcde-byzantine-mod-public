"""Inspect real plume geometry, action boundaries and native cloth settings."""
import bpy,json,sys,hashlib
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent; UNIT=HERE.parent; ART=UNIT.parent
sys.path[:0]=[str(ART/'tools'),str(ART/'hoplite/actions')]
import anim_cookbook as ac,b1_common as b1
source=Path(bpy.data.filepath); sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(source)=='d58ef56f4eb9e9987cbab7a957690706a298e1986794433a1ae28a5ac0353732'
rig=bpy.data.objects[b1.RIG]; prop=bpy.data.objects['Sol_Hand_Siphon']
actions=[]
for a in bpy.data.actions:
 if a.name.startswith(('FS_','Fire_Siphoner_')):
  actions.append({'name':a.name,'range':list(a.frame_range),'channels':len(ac.channelbag(a).fcurves)})
o=bpy.data.objects['IB_Helmet10_plume']; me=o.data; co=np.array([v.co[:] for v in me.vertices])
neighbors={v.index:set() for v in me.vertices}
for e in me.edges:
 a,b=e.vertices; neighbors[a].add(b); neighbors[b].add(a)
seen=set(); components=[]
for i in neighbors:
 if i in seen:continue
 todo=[i]; ids=set()
 while todo:
  n=todo.pop()
  if n in ids:continue
  ids.add(n);todo.extend(neighbors[n]-ids)
 seen|=ids;p=co[sorted(ids)];components.append({'ids':sorted(ids),'bounds':[p.min(0).tolist(),p.max(0).tolist()]})
fields={}
tmp=o.modifiers.new('Inspection only','CLOTH')
for p in tmp.settings.bl_rna.properties:
 if p.identifier in ('quality','mass','air_damping','tension_stiffness','compression_stiffness','shear_stiffness','bending_stiffness','pin_stiffness','use_dynamic_mesh','vertex_group_mass','time_scale','bending_model','tension_damping','compression_damping','shear_damping','bending_damping'):
  fields[p.identifier]={'value':getattr(tmp.settings,p.identifier),'type':p.type,'hard_min':getattr(p,'hard_min',None),'hard_max':getattr(p,'hard_max',None)}
o.modifiers.remove(tmp)
report={'source':str(source),'source_sha256':sha(source),'actions':actions,'plume':{'name':o.name,'vertices':len(me.vertices),'faces':len(me.polygons),'components':components,'local_bounds':[co.min(0).tolist(),co.max(0).tolist()],'world':list(map(list,o.matrix_world)),'parent':o.parent.name,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'parent_inverse':list(map(list,o.matrix_parent_inverse)),'basis':list(map(list,o.matrix_basis)),'materials':[m.name for m in me.materials],'groups':[g.name for g in o.vertex_groups],'modifiers':[m.type for m in o.modifiers],'coords':co.tolist()},'cloth_fields':fields,'active':{'rig':rig.animation_data.action.name,'prop':prop.animation_data.action.name}}
(HERE/'inspection.json').write_text(json.dumps(report,indent=2));print('PLUME INSPECTION',json.dumps({k:v for k,v in report['plume'].items() if k not in ('coords','components','world','parent_inverse','basis')}),flush=True)
for a in actions:
 if any(x in a['name'] for x in ('R10','Reserve_Run_R6','Idle_','Bash','Cheer','R24','Fire_Siphoner_Walk','Fire_Siphoner_Aim')):print('ACTION',json.dumps(a),flush=True)
