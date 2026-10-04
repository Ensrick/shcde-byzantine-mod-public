"""Bound the toe start to preserve the existing stirrup seat; no saved scene."""
import bpy,json,sys
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
H=Path(__file__).resolve().parent;R=H.parents[2];sys.path.insert(0,str(R/'art/tools'));import gear_kit as gk
p=json.loads((H/'probe.json').read_text());bpy.ops.wm.open_mainfile(filepath=p['source']);ob=bpy.data.objects['Cataphract_Varangian_Bracers_Greaves_Boots_R2'];me=ob.data;old=[v.co.copy() for v in me.vertices];parts={a['id']:a for a in p['meshes'][ob.name]['parts']};groups=[parts[18]['vertices']+parts[20]['vertices'],parts[66]['vertices']+parts[68]['vertices']];ids=set(i for a in groups for i in a)
targets={n:gk.world_bvh(bpy.data.objects[n]) for n in ('Cataphract_R6_Original_Straps_Stirrups','Kenchoo_Body_CC0_Gaits_PROOF','Cataphract_R6_Front_Quarter_Armor')}
def contacts():
 co,tris=gk.world_mesh(ob);ts=[list(t) for t in tris if all(int(i) in ids for i in t)];tree=BVHTree.FromPolygons(co.tolist(),ts,all_triangles=True);return {n:len(tree.overlap(t)) for n,t in targets.items()}
before=contacts();trials=[]
for start in (-.035,-.055,-.070,-.085,-.100,-.110):
 for i,v in enumerate(old):me.vertices[i].co=v
 changed=[]
 for group in groups:
  end=min(old[i].y for i in group);front=[old[i].x for i in group if old[i].y<end+.014];c=sum(front)/len(front)
  for i in group:
   v=old[i];t=min(1,max(0,(start-v.y)/(start-end)));q=t**3
   if q:
    me.vertices[i].co=(c+(v.x-c)*(1-.72*q),v.y-.058*q,v.z+.030*q);changed.append(i)
 me.update();bpy.context.view_layer.update();after=contacts();record={'start_y':start,'changed_vertices':len(changed),'before':before,'after':after,'no_contact_increase':all(after[n]<=before[n] for n in before)};trials.append(record);print('## fit',json.dumps(record),flush=True)
(H/'stirrup_fit.json').write_text(json.dumps({'scope':'Static numeric toe-field start audition only, fixed source shoes and actual stirrup/horse/barding surfaces; no visual approval or geometry saved','trials':trials},indent=2))
