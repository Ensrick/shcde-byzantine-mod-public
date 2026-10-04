"""Matched native arm proof: equipped and shield-hidden, all anatomical chains visible."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import shoot_forearm_r79 as e
import rear_continuous_r78 as before
import shield_top_r74 as shield
OUT=HERE.parents[1]/'review/shoot_forearm_r79'
s=e.source.setup();rows=json.loads((e.c.OUT/'fit_probe.json').read_text());frames=[]
for j in range(32):
 f,_=e.source.old.apply(s,j,rows);frames.append(e.cache_source(s,e.source.correct(s,f)))
curve=e.PoseCurve(frames)
e.base.rs.setup_render(e.base.CFG,8);e.base.rs.setup_lights(e.base.CFG,e.base.CFG['lighting']['preset'])
prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
for d in prefs.devices:d.use=d.type=='OPTIX'
bpy.context.scene.cycles.device='GPU';cam=e.base.hc.gk.ensure_camera('R79_Anatomical_Arm_Proof');report=[]
for i in (32,44,56,84):
 f=curve.frame(s,i/e.FPS)
 for label,module in [('before',before),('after',e)]:
  new,r=module.apply(s,f,180);shield.apply(s,new,13,.010,-4,.004,.002);p=new['pose']
  centre=(p.head('upperarm_l')+p.head('hand_l'))/2
  # Camera directions match both candidates (bone positions are unchanged).
  left=e.c.outer_direction(p);front=left.cross(Vector((0,0,1))).normalized()
  for mode in ('equipped','uncovered'):
   for o in s['shieldparts']:o.hide_render=(mode=='uncovered')
   for view,axis in [('front',front),('left_side',left),('quarter',(front+left).normalized())]:
    path=OUT/'_frames'/'proof'/f'{label}_{i+1}_{mode}_{view}.png';path.parent.mkdir(parents=True,exist_ok=True)
    e.base.hc.gk.aim_camera(cam,centre,axis-Vector((0,0,.08)),1.05);e.base.hc.gk.render_png(cam,path,(512,512))
    report.append(dict(label=label,phase=i+1,view=view,mode=mode,path=str(path.relative_to(OUT)),sha256=e.base.sha(path)))
   for o in s['shieldparts']:o.hide_render=False
  print('## ARM PROOF',i+1,label,flush=True)
(OUT/'proof_receipt.json').write_text(json.dumps(dict(images=report,source_hashes={str(Path(m.__file__)):e.base.sha(Path(m.__file__)) for m in (e,before,shield)},only_shield_hidden_for_diagnostic=True,geometry_and_material_edits=False),indent=2))
