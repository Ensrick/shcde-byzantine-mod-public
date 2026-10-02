"""Full-coverage horse armor fitting, isolated and headless."""
import os,sys,json,hashlib,shutil
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4];OUT=R/'art/cataphract/review/barding_r3'
sys.path[:0]=[str(R/'runtime/preview/tools'),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(Path(__file__).parent)]
os.environ['CLOAK_CHECKS']='0'
import unit_cataphract_kenchoo as unit
import render_sprites as rs
from fitted_armor import Armor

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 scene=bpy.context.scene;scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
 if bpy.data.objects.get('Ground'):bpy.data.objects['Ground'].hide_render=True
 OUT.mkdir(parents=True,exist_ok=True);p=unit.Posing();p.cloth_cache=OUT/'_work/cloak';p.cloth_cache.mkdir(parents=True,exist_ok=True)
 for fam in 'AB':
  name=f'cloth_{p.fingerprint[:16]}_idle_{fam}.npz';src=R/'art/cataphract/review/rest_idle_r1/_work/cloth_cache'/name
  if src.exists():shutil.copyfile(src,p.cloth_cache/name)
 p.pose('idle_A',1,False);st=p.st;sc=st.sc;hc=p.cc.hc
 import cat_horse
 frozen=cat_horse.freeze_inputs(unit.INPUTS)
 for path in (Path(__file__),Path(__file__).with_name('fitted_armor.py'),R/'art/cataphract/candidates/barding_r2/barding.py'):
  frozen[str(path.relative_to(R))]=sha(path)
 def geometry(ob):return hashlib.sha256(np.array([list(v.co) for v in ob.data.vertices],dtype=np.float64).tobytes()).hexdigest()
 fixed=[o for o in st.objects()+[p.shield.obj] if o.type=='MESH' and o not in (st.barding,st.skirt.obj,st.plume.obj,st.reins)]
 baseline={o.name:geometry(o) for o in fixed};poses={}
 for phase in range(1,13):
  p.pose('idle_A',phase,False);poses[phase]=np.array([list(map(list,b.matrix_basis)) for b in sc.rig.pose.bones])
 p.pose('idle_A',1,False);armor=Armor(p)
 print('## fitted coverage',armor.report(),flush=True)
 (OUT/'shape_report.json').write_text(json.dumps(armor.report(),indent=2))
 checks=[]
 for phase in range(1,13):
  p.pose('idle_A',phase,False);armor.enable(True);bpy.context.view_layer.update()
  assert np.array_equal(poses[phase],np.array([list(map(list,b.matrix_basis)) for b in sc.rig.pose.bones])),phase
  assert all(geometry(o)==baseline[o.name] for o in fixed),phase
  row={'phase':phase}
  for name,objects in {'horse':[sc.horse_mesh],'rider_legs':[o for o in st.body if o.name in ('Male_Peasant_Legs','Male_Peasant_Feet')],
                       'cape':p.cloak.objects(),'shield':[p.shield.obj],'eyes':[bpy.data.objects[n] for n in ('Kenchoo_Sphere','Kenchoo_Sphere.001')]}.items():
   assert objects,name;tree=p.cc.tree_of(objects)
   row[name]={o.name:p.cc.crossings([o],tree) for o in armor.objects}
  checks.append(row)
 (OUT/'attachment_checks.json').write_text(json.dumps({'idle_samples':checks,'protected_geometry_sha256':baseline,'rider_pose_drift':0,'coverage':'twelve mace idle poses; other actions untested'},indent=2))
 print('## max intersections',{name:max(sum(row[name].values()) for row in checks) for name in checks[0] if name!='phase'},flush=True)
 cam=hc.gk.ensure_camera('Cataphract_Full_Barding_R3');cameras=json.loads((R/'art/cataphract/review/rest_idle_r1/manifest.json').read_text())['cameras']
 palette=(.800,.109,.219)
 def draw(name,facing,horse_only=False,close=None,phase=1):
  sc.tt.rotation_euler.z=0;p.pose('idle_A',phase,False);armor.enable(True)
  st.team_colour(palette);p.cloak.tint(palette);p.shield.tint(palette)
  hidden=[]
  if horse_only:
   for ob in st.body+p.cloak.objects()+[p.shield.obj,st.mace,st.lance,st.pennant,st.reins,st.plume.obj]:
    hidden.append((ob,ob.hide_render));ob.hide_render=True
  sc.tt.rotation_euler.z=hc.facing_turn(facing);bpy.context.view_layer.update()
  if close=='rear':
   pt=sc.horse.matrix_world@Vector((0,.49,.96));scale=1.65
  elif close=='head':
   pt=sc.horse.matrix_world@sc.horse.pose.bones['Head'].matrix@Vector((0,.11,0));scale=1.3
  else:pt=Vector(cameras[str(facing)]['target']);scale=cameras[str(facing)]['ortho']
  hc.gk.aim_camera(cam,pt,Vector(hc.GAME_DIR),scale)
  path=OUT/'frames'/f'{name}.png';path.parent.mkdir(parents=True,exist_ok=True);hc.gk.render_png(cam,path,(640,640))
  for ob,state in hidden:ob.hide_render=state
  print('## rendered',name,flush=True)
 for facing in (7,5,3,6):draw(f'fit_f{facing}',facing)
 for facing in (7,6):draw(f'rear_clear_f{facing}',facing,horse_only=True,close='rear')
 for facing in (5,3):draw(f'head_clear_f{facing}',facing,horse_only=True,close='head')
 if '--fit-only' not in sys.argv:
  for facing in (4,0,1,2):draw(f'fit_f{facing}',facing)
  for phase in range(1,13):draw(f'idle_{phase:02d}_f6',6,phase=phase)
 sc.tt.rotation_euler.z=0;p.pose('idle_A',1,False);armor.enable(True);bpy.context.view_layer.update()
 bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'_work/cataphract_full_barding_R3_PROOF.blend'))
 cat_horse.verify_inputs(frozen)
 (OUT/'manifest.json').write_text(json.dumps({'sources':frozen,'unit_fingerprint':p.fingerprint,'source_blend':str(unit.BLEND.relative_to(R)),
    'baseline_review':'3f0e9f0 / barding_r2','render':{'engine':'CYCLES','samples':8,'lighting':cfg['lighting']['preset'],'pixels':640},
    'scope':'full fitted horse armor only; protected rider/horse source geometry and complete idle rider poses',
    'shape':armor.report(),'review':'pending','installed':False},indent=2))
 print('## complete full coverage fitting review',flush=True)
if __name__=='__main__':main()
