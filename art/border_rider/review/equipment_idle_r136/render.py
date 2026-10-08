"""Native-rendered previews only. No raster edits of character or equipment."""
import bpy,sys,json,hashlib
from pathlib import Path
from mathutils import Vector
O=Path(__file__).resolve().parent;R=O.parents[3]
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import gear_kit as gk,render_sprites as rs
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
views={'front':(0,1,-.12),'quarter':(1,1,-.15),'case_side':(-1,0,-.12),'back':(0,-1,-.12),'game':(0,.8660254,-.5)}
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
args=sys.argv[sys.argv.index('--')+1:];mode=args[0]
rows=json.loads((O/'inputs.json').read_text()) if mode=='bank' else [{'id':'spear_relaxed'},{'id':'spear_attentive'}]
if len(args)>1:rows=[r for r in rows if r['id'] in args[1:]]
records=json.loads((O/(mode+'_frames.json')).read_text()) if len(args)>1 and (O/(mode+'_frames.json')).exists() else {}
for row in rows:
 p=O/(row['id']+('_native_receipt.json' if mode=='probe' else '_receipt.json'))
 rec=json.loads(p.read_text());src=R/rec['candidate'];assert sha(src)==rec['candidate_sha256']
 bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene
 rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 sc.cycles.device='GPU';cam=gk.ensure_camera('R136_Equipment_Review');frames={};start,end=rec['frame_range']
 if mode=='bank':times=[start,(start+end)/2,end] if row['id'] in ('death','arrow_death') else [start];angles=('front','case_side')
 elif mode=='probe':times=[start];angles=tuple(views)
 else:times=list(range(start,end,2));angles=('quarter','case_side','game')
 for j,f in enumerate(times):
  sc.frame_set(int(f),subframe=f-int(f))
  for view in angles:
   gk.aim_camera(cam,Vector((0,-.36,1.38)),Vector(views[view]),5.15)
   dest=O/f'_work/frames/{mode}/{row["id"]}/{view}/{j+1:03d}.png';dest.parent.mkdir(parents=True,exist_ok=True)
   gk.render_png(cam,dest,(640,640) if mode=='probe' else (480,480));frames[dest.relative_to(O).as_posix()]=sha(dest)
 records[row['id']]=dict(candidate=rec['candidate'],candidate_sha256=sha(src),frames=frames,source_phases=times,display_fps=15 if mode=='idle' else None)
 (O/(mode+'_frames.json')).write_text(json.dumps(records,indent=2)+'\n')
 print('## R136 rendered',mode,row['id'],flush=True)
