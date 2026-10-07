"""Inspect the actual independently animated spare shafts before fitting."""
import bpy,json,sys,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;AR=HERE.parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'art/tools'));import anim_cookbook as ac
m=json.loads((AR/'shield_wrist_r85/manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256']
rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']]);scene=bpy.context.scene
names=['Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C','Vanguard_Javelin_Throw','Vanguard_Kite_Shield'];rows=[]
for f in (1,5,17,25,49,57,58,59,60,61,64,65,85,121):
 scene.frame_set(f);bpy.context.view_layer.update();hand=rig.matrix_world@rig.pose.bones['hand_l'].matrix;row={'frame':f,'props':{}}
 for n in names:
  o=bpy.data.objects[n];rel=hand.inverted()@o.matrix_world
  ids={v for p in o.data.polygons if p.material_index==2 for v in p.vertices} if n!='Vanguard_Kite_Shield' else set()
  center=sum((o.data.vertices[v].co for v in ids),Vector())/len(ids) if ids else Vector()
  row['props'][n]={'relative':[list(r) for r in rel],'hide_render':o.hide_render,'axis':list(o.matrix_world.to_3x3().col[2].normalized()),'axis_point':list(Vector((center.x,center.y,0))),'floor':min((o.matrix_world@v.co).z for v in o.data.vertices)}
 rows.append(row)
objects={}
for n in names:
 o=bpy.data.objects[n];objects[n]={'parent':o.parent.name if o.parent else None,'parent_type':o.parent_type,'parent_bone':o.parent_bone,'action':o.animation_data.action.name if o.animation_data and o.animation_data.action else None,'constraints':[{'type':c.type,'target':c.target.name if hasattr(c,'target') and c.target else None,'subtarget':getattr(c,'subtarget',None),'influence':c.influence} for c in o.constraints]}
result={'scene':m['scene'],'sha256':m['sha256'],'action':m['action'],'frames':[scene.frame_start,scene.frame_end],'fps':scene.render.fps,'objects':objects,'rows':rows};(HERE/'source_inventory.json').write_text(json.dumps(result,indent=2)+'\n')
print('## source prop assembly',objects,flush=True)
for r in rows:print('## source phase',r['frame'],{n:{'translation':[v[3] for v in p['relative'][:3]],'axis_point':p['axis_point'],'floor':p['floor'],'hidden':p['hide_render']} for n,p in r['props'].items()},flush=True)
