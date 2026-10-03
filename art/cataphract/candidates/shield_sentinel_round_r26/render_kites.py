"""Compare fourteen approved kite libraries on the SAME immutable rider/horse."""
import bpy,sys,json,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_sentinel_round_r26';FR=OUT/'frames'
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/shields')]
import gear_kit as gk,render_sprites as rs,common as c,load as shields
rec=json.loads((OUT/'manifest.json').read_text());catalog=json.loads((R/'art/cataphract/shields/catalog.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[];checks=[]
def framing(cam,points,d,res):
 d=Vector(d).normalized();rot=d.to_track_quat('-Z','Y').to_matrix();right=np.array(rot.col[0]);up=np.array(rot.col[1]);depth=np.array(d)
 x,y,z=points@right,points@up,points@depth
 center=right*((x.min()+x.max())/2)+up*((y.min()+y.max())/2)+depth*((z.min()+z.max())/2)
 scale=max(float(np.ptp(y)),float(np.ptp(x))/(res[0]/res[1]))*1.08;gk.aim_camera(cam,Vector(center),d,scale)
for v in catalog['entries']:
 source=R/rec['source'];assert c.sha(source)==rec['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
 existing={o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'};rigs={o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'}
 bpy.data.objects['Cataphract_No_Boss_Shield_R20'].hide_render=True;bpy.data.objects['Cataphract_long_kite_Four_Discs_R25'].hide_render=True
 carrier=bpy.data.objects['Cataphract_Shield'];gear=shields.append_variant(v['key'],carrier)
 for role in ['board','paint']:assert c.mesh_hash(gear[role])==v['meshes'][v['objects'][role]]
 for n,h in existing.items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in rigs.items():assert c.rig_hash(bpy.data.objects[n])==h,n
 shields.tint_variant(gear,(.80,.109,.219));rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
 visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground']
 points=np.concatenate([p[np.unique(t)] for o in visible for p,t in [gk.world_mesh(o)] if len(t)]);cam=gk.ensure_camera('Cataphract_R26_Kite_Review');framing(cam,points,(-.94,.34,-.18),(780,900))
 path=FR/(v['key'].replace('/','_')+'_mounted.png');gk.render_png(cam,path,(780,900))
 views.append({'key':v['key'],'path':str(path.relative_to(R)),'sha256':c.sha(path),'shape':v['shape'],'view':'mounted','library_sha256':v['library_sha256'],'base_sha256':rec['source_sha256']})
 checks.append({'key':v['key'],'donor_meshes_preserved':True,'rider_horse_geometry_rigs_preserved':True,'library_sha256':v['library_sha256']});assert c.sha(R/v['library'])==v['library_sha256'];print('## kite mounted',v['key'],flush=True)
(OUT/'kite_media_receipt.json').write_text(json.dumps({'renderer':'Cycles / production hoplite-b / same fixed rider and camera as round shield review','views':views,'checks':checks,'installed':False},indent=2))
