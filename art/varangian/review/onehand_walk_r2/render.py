"""Production review pixels (template: danish_forward_death_r4/render.py): Cycles through composite_review/render.py
helpers, sprite lighting and view transform. Loops: every frame 0-59 (frame 60 = frame 0). Stills: six facings."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
H=Path(__file__).absolute().parent;args=sys.argv[sys.argv.index('--')+1:];REV=Path(args[0]);KEY=args[1];mode=args[2] if len(args)>2 else 'loops';ART=REV.parents[1]
sys.path[:0]=[str(ART/'varangian/composite_review'),str(ART/'tools')];import render as comp
r=json.loads((H/f'build_checks_{KEY}.json').read_text());bpy.ops.wm.open_mainfile(filepath=r['candidate']);comp.setup_camera(360,10);sc=bpy.context.scene;sc.cycles.device='CPU';sc.render.use_motion_blur=False;comp.rs.set_view(sc,comp.CFG['render']['view_transform'],comp.CFG['render']['look'])
turn=bpy.data.objects['Shared_Humanoid_Height'];out=H/'out'/f"{KEY}_{r['candidate_sha256'][:8]}";out.mkdir(parents=True,exist_ok=True);(out/'stills').mkdir(exist_ok=True);bank={}
def view(n,facing,elev,w,h,ortho,focus_z=.95):
 theta=math.radians((3-facing)*45);turn.rotation_euler.z=theta;focus=Vector((0,0,focus_z));a=math.radians(elev);sc.camera.location=focus+Vector((0,-6*math.cos(a),6*math.sin(a)));sc.camera.rotation_euler=(focus-sc.camera.location).to_track_quat('-Z','Y').to_euler();sc.render.resolution_x=w;sc.render.resolution_y=h;sc.camera.data.ortho_scale=ortho;bpy.context.view_layer.update();bank[n]=dict(candidate_sha256=r['candidate_sha256'],matrix=[list(v) for v in sc.camera.matrix_world],turn_radians=theta,facing=facing,elevation_deg=elev,focus=list(focus),orthographic_scale=ortho,resolution=[w,h])
if mode=='stills':
 sc.cycles.samples=16
 for f in [0,8,15,23,30,38,45,53]:
  sc.frame_set(f)
  for n,face in [('front',3),('right',1),('rear',7),('left',5),('quarter',2),('left_front',4)]:view(n,face,10,420,440,2.75);comp.shot(out/'stills'/f'{f:03d}_{n}.png')
else:
 # Leg and boot close-ups (author 2026-10-06): front and side, below the belt.
 views=[('game',2,30,360,420,2.9,.95),('close',2,12,600,640,2.35,.95),('side',1,10,440,460,2.7,.95),('legs_front',3,6,480,420,1.25,.42),('legs_side',1,6,520,420,1.35,.42)]
 only=args[3].split(',') if len(args)>3 else None
 for n,face,elev,w,h,ortho,fz in views:
  if only and n not in only:continue
  folder=out/n;folder.mkdir(exist_ok=True)
  for f in range(0,60):
   p=folder/f'{f:03d}.png'
   if p.exists():continue
   sc.frame_set(f);view(n,face,elev,w,h,ortho,fz);comp.shot(p)
bf=H/f'camera_{KEY}_{mode}.json';prev=json.loads(bf.read_text()) if bf.exists() else {};prev={k:v for k,v in prev.items() if v.get('candidate_sha256')==r['candidate_sha256']};prev.update(bank);bf.write_text(json.dumps(prev,indent=1));print('ONEHAND_WALK_PIXELS_READY',KEY,mode,flush=True)
