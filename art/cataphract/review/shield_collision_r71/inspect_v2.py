"""Actual rendered assembly versus actual deformed surfaces, not hull proxies."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from intake import *
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
from contact_geometry import crossing_pairs
stem=sys.argv[sys.argv.index('--stem')+1] if '--stem' in sys.argv else 'round_v2_point'
bpy.ops.wm.open_mainfile(filepath=str(S));s=bpy.context.scene;s.frame_set(1);bpy.context.view_layer.update()
carrier=bpy.data.objects['Cataphract_Shield'];first=carrier.matrix_world.copy();carrier.animation_data_clear();carrier.parent=None
raw=np.load(W/(stem+'_raw.npz'));center=raw['center'];rows=raw['world']
parts=[o for o in s.objects if not o.hide_render and not o.hide_get() and 'Cataphract_Round_' in o.name]
targets=['Cataphract_Varangian_Torso_R1','Cataphract_Varangian_Bracers_Greaves_Boots_R2','Cataphract_Varangian_Gloved_Hands_R2','Kenchoo_Body_CC0_Gaits_PROOF']
report=[]
def set_frame(f):
 s.frame_set(min(f,193));bpy.context.view_layer.update();carrier.matrix_world=Matrix(rows[f-1])@Matrix.Translation(-center)@first;bpy.context.view_layer.update()
for f in [1,15,21,29,41,49,61,73,113,153,193,300,400]:
 set_frame(f);item={'frame':f,'parts':{}}
 for o in parts:
  v,t=gk.world_mesh(o);tree=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
  contacts={}
  for n in targets:
   bv,bt=gk.world_mesh(bpy.data.objects[n]);b=BVHTree.FromPolygons(bv.tolist(),bt.tolist(),all_triangles=True);pairs=tree.overlap(b)
   contacts[n]={'broad_pairs':len(pairs),'segment_triangle_crossings':crossing_pairs(v,t,bv,bt,pairs)}
  item['parts'][o.name]={'floor_z':float(v[:,2].min()),'contacts':contacts}
 report.append(item)
(H/(stem+'_contact.json')).write_text(json.dumps(report,indent=2),encoding='utf-8')
print('## contact frames',json.dumps(report),flush=True)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text(encoding='utf-8'));rs.setup_render(cfg,6);rs.setup_lights(cfg,cfg['lighting']['preset']);s.render.threads=2
cam=gk.ensure_camera('R71 diagnostic camera')
for f in [29,49,73]:
 set_frame(f)
 board=next(o for o in parts if '_board_' in o.name);v,t=gk.world_mesh(board);target=Vector(v.mean(0))
 for name,d in [('outside',(-1,-.3,-.4)),('inside',(.8,.5,-.6))]:
  gk.aim_camera(cam,target,d,1.5);gk.render_png(cam,W/(stem+'_keys')/(name+f'_{f:03d}.png'),(500,500))
print('## diagnostic keys ready',stem,flush=True)
