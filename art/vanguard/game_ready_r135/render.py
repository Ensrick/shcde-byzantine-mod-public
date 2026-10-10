"""Current production geometry/shadow path, safe mask slots, approved appearance."""
import argparse,ast,hashlib,json,math,sys,importlib.util,shutil
from pathlib import Path
import bpy,numpy as np
H=Path(__file__).resolve().parent;R=H.parents[2]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
ap=argparse.ArgumentParser();ap.add_argument('--plan',required=True);ap.add_argument('--group',required=True);ap.add_argument('--smoke',action='store_true');ap.add_argument('--patterns',default='all');a=ap.parse_args(sys.argv[sys.argv.index('--')+1:])
plan=json.loads(Path(a.plan).read_text());O=Path(plan['output'])
for p,h in plan['script_hashes'].items():assert sha(R/p)==h,(p,'source changed')
g=next(x for x in plan['groups'] if x['name']==a.group);assert sha(g['scene'])==g['sha256'].lower()
sys.path[:0]=[str(R/'art/tools'),str(R/'art/hoplite/sprites')]
import anim_cookbook as ac,render_sprites as rs
def mod(name,path):
 s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
paint=mod('paint135',H.parent/'appearance_r132/pattern_adapter.py');spat=mod('spat135',H.parent/'spathion_r129/adapter.py');fitter=mod('fit135',H.parent/'spathion_r131/fit.py');brightness=mod('brightness135',H.parent/'team_review_r134/materials.py')
resources=mod('resources135',H/'resources.py')
bpy.ops.wm.open_mainfile(filepath=g['scene']);scene=bpy.context.scene;action=bpy.data.actions[g['action']]
rigs=[o for o in scene.objects if o.type=='ARMATURE' and o.animation_data and o.animation_data.action==action]
if not rigs:rigs=[o for o in scene.objects if o.type=='ARMATURE' and any(m.type=='ARMATURE' and m.object==o for ob in scene.objects if ob.type=='MESH' and not ob.hide_render for m in ob.modifiers)]
assert len(rigs)==1;ac.play(rigs[0],action);scene.frame_set(1)
if g['name'].endswith('_sword'):
 for o in scene.objects:
  if o.name.startswith('Vanguard_Javelin'):o.hide_render=True
table=bpy.data.objects['Shared_Humanoid_Height'];table.rotation_euler.z=0;bpy.context.view_layer.update()
patterns=plan['patterns'] if a.patterns=='all' else [x for x in plan['patterns'] if x['key'] in a.patterns.split(',')]
paint.install(patterns[0]);spat.fit();fitter.apply();brightness.apply();paint.set_team(None)
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);scene.render.use_motion_blur=False;scene.render.use_border=False;scene.cycles.device='GPU'
pref=bpy.context.preferences.addons['cycles'].preferences;pref.compute_device_type='CUDA';pref.get_devices()
for d in pref.devices:d.use=d.type=='CUDA'
assert any(d.use for d in pref.devices)
cam=rs.Camera(cfg);lighting=rs.setup_lights(cfg,cfg['lighting']['preset']);bpy.data.objects['Ground'].hide_render=True
path=R/'runtime/preview/tools/render_identity_sprites.py';tree=ast.parse(path.read_text(encoding='utf-8'));names={'render_collections','rendered_meshes','Geometry','emission'}
exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names],type_ignores=[]),str(path),'exec'),globals())
class ActiveGeometry(Geometry):
 def meshes(self):
  obs=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and (any(c in self.collections for c in o.users_collection) or any(c.name.startswith('Vanguard_R129_Spathion') for c in o.users_collection))]
  return obs,[o for o in obs if not o.name.startswith(('Vanguard_Javelin','Vanguard_Death_Javelin','Vanguard_Death_Spare','Vanguard_Death_Blood'))]
samples=g['samples'][:1] if a.smoke else g['samples'];receipts=[];geometry_cache={};cache_checks=[]
for pattern in patterns:
 paint.set_pattern(pattern);paint.set_team(None)
 geo=ActiveGeometry(cfg,cam,());visible,_=geo.meshes();out=O/'raw'/pattern['key']/g['name'];out.mkdir(parents=True,exist_ok=True)
 indices={o.data:tuple(f.material_index for f in o.data.polygons) for o in visible};rows=[]
 for phase,frame in enumerate(samples):
  resources.require(O,minimum_commit=2*2**30,minimum_disk=2**30)
  scene.frame_set(math.floor(frame),subframe=frame%1)
  for facing in range(8):
   table.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();key=f'p{phase:03d}_d{facing}'
   # Pattern shaders change paint only. The sole geometric switch is the boss
   # modifier. Reuse identical posed shadow data across that same switch state;
   # independently recompute all facings at start/middle/end for each pattern.
   # Never cache images, masks, poses or a different action/source scene.
   token=(bool(pattern['keep_boss']),phase,facing,tuple(o.name for o in visible))
   prior=geometry_cache.get(token)
   if prior is None or phase in {0,len(samples)//2,len(samples)-1}:
    rec=geo.frame(key,out)
    if prior is not None:
     assert rec==prior[0],('geometry cache bounds differ',pattern['key'],key)
     with np.load(out/(key+'.shadow.npz')) as fresh,np.load(prior[1]) as old:
      assert np.array_equal(fresh['pts32'],old['pts32']),('geometry cache points differ',key)
      ft=out/str(fresh['topology']);ot=prior[1].parent/str(old['topology'])
      assert np.array_equal(np.load(ft),np.load(ot)),('geometry cache triangles differ',key)
     cache_checks.append((pattern['key'],phase,facing))
    else:geometry_cache[token]=(dict(rec),out/(key+'.shadow.npz'))
   else:
    rec=dict(prior[0]);src=prior[1]
    with np.load(src) as data:topology=str(data['topology'])
    dest=out/topology
    if not dest.exists():shutil.copy2(src.parent/topology,dest)
    shutil.copy2(src,out/(key+'.shadow.npz'))
   assert rec['rendered_objects']>10 and rec['shadow_triangles']>0
   lo,bo,hi,to=rec['bounds_px'];assert min(lo,bo)>2 and max(hi,to)<382,(key,rec)
   image=out/(key+'.png')
   if not image.exists():scene.render.filepath=str(image);bpy.ops.render.render(write_still=True)
   rows.append({'key':key,'phase':phase,'facing':facing,'source_frame':frame,'slot':f"body_skirmisher-{g['first']+phase*8+facing}",'alt':False,'image':image.name,'raw_mask':key+'_raw_m.png','shadow':key+'.shadow.npz',**rec})
  print('R135',pattern['key'],g['name'],'beauty',phase+1,'/',len(samples),flush=True)
 saved=paint.apply_mask(visible);assert all(tuple(f.material_index for f in d.polygons)==v for d,v in indices.items());rs.set_view(scene,'Raw','None')
 for rec in rows:
  resources.require(O,minimum_commit=2*2**30,minimum_disk=2**30)
  scene.frame_set(math.floor(rec['source_frame']),subframe=rec['source_frame']%1);table.rotation_euler.z=math.radians((3-rec['facing'])*45);bpy.context.view_layer.update();dest=out/rec['raw_mask']
  if not dest.exists():scene.render.filepath=str(dest);bpy.ops.render.render(write_still=True)
 paint.restore_mask(saved);rs.set_view(scene,'Standard','None');assert all(tuple(f.material_index for f in d.polygons)==v for d,v in indices.items())
 record={'schema':'preview_unit_raw/1','unit':'Vanguard','file':'body_skirmisher','block':g['name'],'camera':cam.info(),'lighting':lighting,'shadow':cfg['shadow'],'mask':cfg['mask'],'atlas_pixels_per_unit':64,'frames':rows,'source':g,'config_sha256':sha(R/'art/hoplite/sprites/sprite_config.json'),'samples':16,'device':'CUDA','geometry_cache_checks':[x for x in cache_checks if x[0]==pattern['key']],'limits':'Approved current motion retained; no retarget or scene writes. Material/equipment appearance export. Same-boss shadow cache checked independently on every facing at start/middle/end.'}
 (out/'frames.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8');receipts.append({'pattern':pattern['key'],'frames':len(rows)})
assert sha(g['scene'])==g['sha256'].lower();print('R135 GROUP COMPLETE',g['name'],receipts,flush=True)
