"""Export the exact approved saved scene: dense dig, seven paints, eight facings."""
import bpy,sys,json,hashlib,math,argparse,importlib.util,types
from pathlib import Path
from mathutils import Matrix,Vector
H=Path(__file__).resolve().parent;ROOT=H.parents[2];UNIT=H.parent
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def mod(name,path):
 sp=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m);return m
p=argparse.ArgumentParser();p.add_argument('--baseline',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--pattern',type=int,required=True);p.add_argument('--smoke',action='store_true');p.add_argument('--device',choices=('CPU','GPU'),default='CPU');p.add_argument('--bounded',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
base=json.loads((a.baseline/'baseline.json').read_text());scene_path=ROOT/base['approved_scene']['path'];assert sha(scene_path)==base['approved_scene']['sha256'];assert Path(bpy.data.filepath).resolve()==scene_path.resolve()
gate=mod('_r82_gate',UNIT/'review/dig_belt_axe_r81/export_gate.py');gate.validate()
attachment=json.loads((UNIT/'review/dig_belt_axe_r81/out/build_v3_receipt.json').read_text());attachment_rows=[]
scene=bpy.context.scene;scene.frame_set(1);rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];board=next(o for o in scene.objects if o.name=='Sentinel_Alt_Round_R8_VikingShieldWood_Circle.000')
item=base['patterns'][a.pattern-1];assert item['number']==a.pattern
if a.pattern!=1:
 original=[tuple(v.co) for v in board.data.vertices];source=Path(item['resolved_input']);assert sha(source)==item['candidate_sha256']
 with bpy.data.libraries.load(str(source),link=False) as (src,dst):dst.objects=[n for n in src.objects if 'VikingShieldWood_Circle.000' in n]
 assert len(dst.objects)==1 and [tuple(v.co) for v in dst.objects[0].data.vertices]==original
 board.data=dst.objects[0].data
 depth=mod('_r82_depth',UNIT/'review/team_depth_r65/materials.py')
 depth.apply([m for m in board.data.materials if m and m.use_nodes and m.node_tree.nodes.get('SHCDE_Team_Color') and not m.node_tree.nodes.get('Team_Shield_Depth_R65')])
for mat in bpy.data.materials:
 if not mat.use_nodes:continue
 for node in mat.node_tree.nodes:
  if node.get('team_preview'):node.inputs[2].default_value=(1,1,1,1)
  if node.name=='SHCDE_Team_Color':node.outputs[0].default_value=(.67,.67,.67,1)
for name in ('Sentinel_Bow','Sentinel_B3_String'):assert bpy.data.objects[name].hide_render
sys.path[:0]=[str(ROOT/'art/hoplite/sprites'),str(ROOT/'runtime/preview/tools')];import render_sprites as rs
path=ROOT/'runtime/preview/tools/render_unit_sprites.py';generic=types.ModuleType('_r82_geometry');generic.__file__=str(path);exec(compile(path.read_text().split('\ndef main():')[0],str(path),'exec'),generic.__dict__)
cfg=json.loads((UNIT/'game_ready_r66/sprite_config.json').read_text());rs.setup_render(cfg,64);lights=rs.setup_lights(cfg,cfg['lighting']['preset']);cam=rs.Camera(cfg)
if a.device=='GPU':
 prefs=bpy.context.preferences.addons['cycles'].preferences;prefs.compute_device_type='OPTIX';prefs.get_devices()
 for d in prefs.devices:d.use=d.type=='OPTIX'
 assert any(d.use for d in prefs.devices)
scene.cycles.device=a.device;scene.render.use_persistent_data=True;scene.render.dither_intensity=0;scene.render.use_motion_blur=False;scene.render.use_border=False;bpy.context.view_layer.material_override=None
# Native actions are authored in world coordinates. Parent their complete root
# hierarchy to a new identity turntable; evaluated local curves remain exact.
tt=bpy.data.objects.new('R82_Dig_Turntable',None);scene.collection.objects.link(tt)
roots=[o for o in scene.objects if o!=tt and o.parent is None and o.type not in ('CAMERA','LIGHT')]
for o in roots:o.parent=tt;o.matrix_parent_inverse=Matrix.Identity(4)
geo=generic.Geometry(cfg,cam,('Ground','R13_Review_Ground'));mask=mod('_r82_mask',UNIT/'game_ready_r66/render.py').Mask()
out=a.out/'raw/dig';out.mkdir(parents=True,exist_ok=True);records=[];phases=(0,31,63) if a.smoke else range(64)
def pose(index,facing):
 f=1+384*index/63;scene.frame_set(math.floor(f),subframe=f%1);tt.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update();
 axe=bpy.data.objects[attachment['axe']];armor=bpy.data.objects[attachment['armor']];e=armor.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=e.to_mesh();aa,bb,cc=[e.matrix_world@mesh.vertices[k].co for k in attachment['anchor_triangle']];e.to_mesh_clear();xx=(bb-aa).normalized();nn=(bb-aa).cross(cc-aa).normalized();yy=nn.cross(xx);belt=Matrix.Translation((aa+bb+cc)/3)@Matrix((xx,yy,nn)).transposed().to_4x4();pivot=Vector((0,0,attachment['loop_z']));error=(axe.matrix_world@pivot-belt@Matrix(attachment['rel'])@pivot).length;assert error<1e-5,('Lost axe attachment',index,facing,error);attachment_rows.append({'phase':index,'facing':facing,'pivot_error_m':error});return f
for index in phases:
 for facing in range(8):
  f=pose(index,facing);key=f'dig_p{index+1:02}_f{facing}';rec={'key':key,'block':'dig','phase':index+1,'facing':facing,'alt':False,'slot':f'body_archer-{29952+(a.pattern-1)*2048+index*8+facing}','source':{'source':base['approved_scene']['path'],'sha256':base['approved_scene']['sha256'],'action':'approved_r47_dig','pattern':item['key'],'pattern_sha256':item['candidate_sha256']},'native_source_frame':f}
  rec.update(geo.frame(key,out));rec.update(image=key+'.png',raw_mask=key+'_raw_m.png',shadow=key+'.shadow.npz');records.append(rec)
for is_mask,field in ((False,'image'),(True,'raw_mask')):
 mask.set(is_mask)
 for n,rec in enumerate(records):
  pose(rec['phase']-1,rec['facing'])
  if a.bounded:
   # Retain the complete canvas/pixel grid and 32 pixels beyond ALL evaluated
   # body/shadow bounds; only transparent empty background rays are skipped.
   x0,y0,x1,y1=rec['bounds_px'];w=scene.render.resolution_x;h=scene.render.resolution_y
   scene.render.use_border=True;scene.render.use_crop_to_border=False
   scene.render.border_min_x=max(0,math.floor(x0-32)/w);scene.render.border_max_x=min(1,math.ceil(x1+32)/w)
   scene.render.border_min_y=max(0,(h-math.ceil(y1+32))/h);scene.render.border_max_y=min(1,(h-math.floor(y0-32))/h)
  scene.render.filepath=str(out/rec[field]);bpy.ops.render.render(write_still=True)
  if n%32==0:print('R82_RENDER',a.pattern,field,n+1,len(records),flush=True)
mask.set(False);assert sha(scene_path)==base['approved_scene']['sha256']
(a.out/'attachment_checks.json').write_text(json.dumps({'samples':len(attachment_rows),'maximum_pivot_error_m':max(r['pivot_error_m'] for r in attachment_rows),'rows':attachment_rows},indent=1)+'\n')
man={'schema':'preview_unit_raw/1','unit':'Sentinel','file':'body_archer','group':'dig','camera':cam.info(),'render':cfg['render'],'shadow':cfg['shadow'],'mask':cfg['mask'],'lighting':lights,'atlas_pixels_per_unit':cfg['atlas']['pixels_per_unit'],'readability':{'shaft_scale':None},'frames':records,'pattern':item,'renderer_sha256':sha(__file__),'render_backend':a.device,'render_region_margin':32 if a.bounded else None,'smoke':a.smoke}
(out/'frames.json').write_text(json.dumps(man,indent=1)+'\n');print('R82_COMPLETE',a.pattern,len(records),flush=True)
