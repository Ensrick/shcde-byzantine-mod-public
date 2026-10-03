"""Final saved tracks, authentic Cycles lighting, no changes saved to the master."""
import bpy,sys,json,math,hashlib
from pathlib import Path
from mathutils import Vector
HERE=Path(__file__).resolve().parent;UNIT=HERE.parent;ART=UNIT.parent
sys.path[:0]=[str(HERE),str(ART/'tools'),str(UNIT),str(UNIT/'carry_candidate')]
import finish_common,gear_kit as gk,fs_look,team_review_r22 as team
r=json.loads((HERE/'final_receipt.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256'];scene=bpy.context.scene
fs_look.metal_look();fs_look.review_render(scene,transparent=True);scene.cycles.samples=4;scene.cycles.use_denoising=True;team.apply('red');bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0
if bpy.data.objects.get('Ground'):bpy.data.objects['Ground'].hide_render=True
cam=gk.three_quarter_camera(name='FS_Finish_Final_Review');root=HERE/'review';root.mkdir(exist_ok=True)
mode=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'cores'
assert mode in ('cores','deaths','aims','all'),mode
if mode in ('cores','all'):
 for label in ('rest','ready','inspection','walk','run','vertical','diagonal','cheer'):
  spec=r['pairs'][label];folder=root/'cores'/label;folder.mkdir(parents=True,exist_ok=True)
  for i,u in enumerate((.2,.6)):
   finish_common.pose(r,label,1+u*(spec['range'][1]-1));gk.aim_camera(cam,Vector((0,-.08,.9)),(.7,1,-.22),3.0);gk.render_png(cam,folder/f'{i:03d}.png',(320,380))
  print('FINAL CORE REVIEW',label,flush=True)
if mode in ('deaths','all'):
 for label in ('death_arrow','death_forward'):
  folder=root/label;folder.mkdir(parents=True,exist_ok=True)
  for i in range(31):
   finish_common.pose(r,label,1+89*i/30);gk.aim_camera(cam,Vector((0,.1,.73)),(.65,1,-.35),3.6);gk.render_png(cam,folder/f'{i:03d}.png',(360,380))
  print('FINAL DEATH REVIEW',label,flush=True)
if mode in ('aims','all'):
 for variant in ('low','high'):
  folder=root/('aim_loop_'+variant);folder.mkdir(parents=True,exist_ok=True)
  timeline=[('rest_to_aim_'+variant,1+48*i/12) for i in range(13)]+[('aim_'+variant,1)]*5+[('aim_'+variant+'_to_rest',1+48*i/12) for i in range(13)]
  for i,(label,t) in enumerate(timeline):
   finish_common.pose(r,label,t);gk.aim_camera(cam,Vector((0,-.1,.9)),(.75,1,-.18),3.0);gk.render_png(cam,folder/f'{i:03d}.png',(360,400))
  print('FINAL AIM CYCLE REVIEW',variant,flush=True)
assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==r['candidate_sha256']
