"""Locate actual hand/weapon pairs before interpreting a closed-grip contact."""
import bpy,sys,json,math,hashlib,shutil
from pathlib import Path
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;B=R/'art/varangian/review/sword_walk_blade_roll_r1';O=B/'r3';O.mkdir(exist_ok=False)
shutil.copy2(H/'preview_r2.py',B/'r2/failed_preview_r2.py')
(B/'r2/failure_record.json').write_text(json.dumps({'reason':'All roll trials failed blanket all-mesh contact gate.90deg reported zero torso/backing/head/shield pairs but610 Arms pairs. Need locate exact weapon part and hand/finger/arm regions before choosing repair; no full-hand waiver.','log_sha256':hashlib.sha256((B/'render_r2.log').read_bytes()).hexdigest()},indent=2),encoding='utf-8')
bpy.ops.wm.open_mainfile(filepath=str(R/'art/varangian/review/onehand_walk_r2/Varangian_OneHand_Walk_R2_sword.blend'),load_ui=False);bpy.context.scene.frame_set(15);bpy.context.view_layer.update()
w=bpy.data.objects['Varangian_Core_sword_shield_Weapon'];a=bpy.data.objects['Male_Peasant_Arms'];base=w.matrix_world.copy();rows=[]
def geometry(o):
 e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles();v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];local=[list(p.co) for p in m.vertices];mi=[p.material_index for p in m.loop_triangles];groups={g.index:g.name for g in o.vertex_groups};weights=[{groups[g.group]:g.weight for g in p.groups} for p in m.vertices];e.to_mesh_clear();return v,t,local,mi,weights
av,at,al,ami,aw=geometry(a);ab=BVHTree.FromPolygons(av,at,all_triangles=True)
for roll in [0,90]:
 w.animation_data_clear();w.matrix_world=base@Matrix.Rotation(math.radians(roll),4,'Z');bpy.context.view_layer.update();wv,wt,wl,wmi,ww=geometry(w);pairs=BVHTree.FromPolygons(wv,wt,all_triangles=True).overlap(ab);parts={};z=[];groups={};entries=[]
 for i,j in pairs:
  name=w.data.materials[wmi[i]].name;parts[name]=parts.get(name,0)+1;lo=min(wl[k][2] for k in wt[i]);hi=max(wl[k][2] for k in wt[i]);z.append((lo,hi));entry={'weapon_triangle':i,'arm_triangle':j,'material':name,'weapon_local_z':[lo,hi],'arm_vertex_groups':[aw[k] for k in at[j]]};entries.append(entry)
  for k in at[j]:
   for n,val in aw[k].items():
    if val>.05:groups[n]=max(groups.get(n,0),val)
 rows.append({'roll':roll,'pair_count':len(pairs),'parts':parts,'weapon_local_z_range':[min(x[0] for x in z),max(x[1] for x in z)] if z else None,'contact_groups':groups,'pairs':entries})
(O/'grip_audit.json').write_text(json.dumps(rows,indent=2),encoding='utf-8');print('GRIP_AUDIT_SUMMARY',json.dumps([{k:v for k,v in row.items() if k!='pairs'} for row in rows]),flush=True)
