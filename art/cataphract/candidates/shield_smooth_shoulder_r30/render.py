"""Preview seven smooth-shoulder almond kites on unchanged mounted assembly."""
import bpy,sys,json,numpy as np,argparse
from pathlib import Path
from mathutils import Vector,Matrix
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/shield_smooth_shoulder_r30';FR=OUT/'frames';FR.mkdir(exist_ok=True)
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7'),str(R/'art/cataphract/shields')]
import gear_kit as gk,render_sprites as rs,common as c,load as shields
rec=json.loads((OUT/'manifest.json').read_text());base=json.loads((R/'art/cataphract/review/shield_sentinel_round_r26/manifest.json').read_text());cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());views=[]
args=argparse.ArgumentParser();args.add_argument('--detail-only',action='store_true');args=args.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if args.detail_only:views=[v for v in json.loads((OUT/'media_receipt.json').read_text())['views'] if v['view']!='detail']
source=R/base['source'];assert c.sha(source)==base['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source))
protected={'meshes':{o.name:c.mesh_hash(o) for o in bpy.context.scene.objects if o.type=='MESH'},'rigs':{o.name:c.rig_hash(o) for o in bpy.context.scene.objects if o.type=='ARMATURE'},'materials':{m.name:c.material_hash(m) for m in bpy.data.materials}}
bpy.data.objects['Cataphract_No_Boss_Shield_R20'].hide_render=True;bpy.data.objects['Cataphract_long_kite_Four_Discs_R25'].hide_render=True
carrier=bpy.data.objects['Cataphract_Shield'];carrier.hide_render=True
rs.setup_render(cfg,16);rs.setup_lights(cfg,'hoplite-b');sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False;sc.render.use_border=False
cam=gk.ensure_camera('Cataphract_R30_Review');current=[]
def frame(d):
 visible=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.name!='Ground'];points=np.concatenate([p[np.unique(t)] for o in visible for p,t in [gk.world_mesh(o)] if len(t)])
 d=Vector(d).normalized();rot=d.to_track_quat('-Z','Y').to_matrix();right=np.array(rot.col[0]);up=np.array(rot.col[1]);depth=np.array(d)
 x,y,z=points@right,points@up,points@depth;center=right*((x.min()+x.max())/2)+up*((y.min()+y.max())/2)+depth*((z.min()+z.max())/2)
 scale=max(float(np.ptp(y)),float(np.ptp(x))/(780/900))*1.08;gk.aim_camera(cam,Vector(center),d,scale)
def record(v,label,res=(780,900)):
 path=FR/f"{v['key'].split('/')[1]}_{label}.png";gk.render_png(cam,path,res);views.append({'key':v['key'],'view':label,'path':str(path.relative_to(R)),'sha256':c.sha(path),'library_sha256':v['library_sha256'],'base_sha256':base['source_sha256']});print('## smooth shoulder rendered',v['key'],label,flush=True)
for v in rec['variants']:
 if args.detail_only and v['key']!='almond_kite/chi_rho_gold':continue
 for o in current:bpy.data.objects.remove(o,do_unlink=True)
 library=R/v['library'];assert c.sha(library)==v['library_sha256']
 with bpy.data.libraries.load(str(library),link=False) as (src,dst):
  assert set(src.objects)==set(v['objects'].values());names=tuple(src.objects);dst.objects=list(names)
 by_name=dict(zip(names,dst.objects));objects={r:by_name[n] for r,n in v['objects'].items()};current=list(dst.objects)
 for o in current:bpy.context.scene.collection.objects.link(o)
 root=objects['anchor'];root.parent=carrier;root.matrix_parent_inverse=Matrix.Identity(4);root.matrix_basis=Matrix.Identity(4);bpy.context.view_layer.update()
 shields.tint_variant(objects,(.80,.109,.219))
 if not args.detail_only:frame((-.94,.34,-.18));record(v,'mounted')
 if v['key']=='almond_kite/chi_rho_gold':
  if not args.detail_only:
   for direction,label in [((0,.99,-.14),'front'),((.99,0,-.14),'rear_shield')]:frame(direction);record(v,label)
  board=objects['board'];center=carrier.matrix_world@Vector((.4332,-.0063,.11275342));gk.aim_camera(cam,center,(-.94,.34,-.08),1.52);record(v,'detail',(760,900))
 for n,h in protected['meshes'].items():assert c.mesh_hash(bpy.data.objects[n])==h,n
 for n,h in protected['rigs'].items():assert c.rig_hash(bpy.data.objects[n])==h,n
 for n,h in protected['materials'].items():assert c.material_hash(bpy.data.materials[n])==h,n
 assert c.sha(library)==v['library_sha256']
assert c.sha(source)==base['source_sha256']
(OUT/'media_receipt.json').write_text(json.dumps({'views':views,'original_rider_horse_meshes_rigs_materials_preserved':True,'source':base['source'],'source_sha256':base['source_sha256'],'renderer':'Cycles / production hoplite-b / same mounted camera as R26','installed':False},indent=2))
