import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent; R=HERE.parents[3]; OUT=R/'art/cataphract/review/rider_skirt_fit_r11'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
ob=bpy.data.objects['Cataphract_Varangian_Torso_R1'];raw=np.array([list(v.co) for v in ob.data.vertices]);co,tr=gk.world_mesh(ob)
adj=[set() for v in raw]
for e in ob.data.edges:
 a,b=e.vertices;adj[a].add(b);adj[b].add(a)
seen=set();parts=[]
for i in range(len(raw)):
 if i in seen:continue
 stack=[i];seen.add(i);p=[]
 while stack:
  a=stack.pop();p.append(a)
  for b in adj[a]-seen:seen.add(b);stack.append(b)
 parts.append(p)
parts.sort(key=len,reverse=True);records=[]
palette=[(1,.05,.03,1),(.04,.7,.1,1),(.05,.2,1,1),(1,.55,.02,1),(.7,.04,1,1),(.01,.7,.7,1)]
mats=[]
for i,col in enumerate(palette):
 mat=bpy.data.materials.new('R11_DIAGNOSTIC_COMPONENT_'+str(i));mat.use_nodes=True;bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=col;bs.inputs['Roughness'].default_value=.65;mats.append(mat);ob.data.materials.append(mat)
for n,p in enumerate(parts):
 pset=set(p);faces=[f for f in ob.data.polygons if all(v in pset for v in f.vertices)];rec={'id':n,'vertices':p,'count':len(p),'raw_bounds':[raw[p].min(0).tolist(),raw[p].max(0).tolist()],'world_bounds':[co[p].min(0).tolist(),co[p].max(0).tolist()],'materials':{str(mi):sum(f.material_index==mi for f in faces) for mi in (0,1)}};records.append(rec)
 for f in faces:f.material_index=2+(n%6)
(OUT/'regions.json').write_text(json.dumps(records,indent=2))
print('## components',json.dumps([{k:v for k,v in r.items() if k!='vertices'} for r in records]),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,12);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False
frames=OUT/'frames';frames.mkdir(exist_ok=True)
for facing in [3,1,5]:
 bpy.data.objects['Review_Turntable'].rotation_euler.z=np.deg2rad((3-facing)*45);bpy.context.view_layer.update()
 target=bpy.data.objects['AnimalArmature'].matrix_world@Vector((0,-.30,1.39));cam=gk.ensure_camera('R11_Region_Proof');gk.aim_camera(cam,target,Vector((0,.978,-.208)),1.05);gk.render_png(cam,frames/('selection_f'+str(facing)+'.png'),(900,850))
