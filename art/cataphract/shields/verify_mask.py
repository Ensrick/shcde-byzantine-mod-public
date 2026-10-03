"""Render native-mask regression proofs for keyed Chi-Rho and opaque stripes."""
import bpy,sys,json,ast,numpy as np
from pathlib import Path
from mathutils import Vector
R=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent;OUT=HERE/'_work/mask_proof'
sys.path[:0]=[str(HERE),str(R/'runtime/preview/tools'),str(R/'art/tools'),str(R/'art/hoplite/sprites'),str(R/'art/cataphract/candidates/rear_trim_r7')]
from load import append_variant,tint_variant
from team_mask import TeamMask
import common as c,gear_kit as gk,render_sprites as rs
nativefile=R/'runtime/preview/tools/render_identity_sprites.py';nativehash=c.sha(nativefile)
# That file calls main() unconditionally. Execute only its actual emission
# helper and TeamMask class definitions, avoiding renderer/argparse side effects.
nodes=[n for n in ast.parse(nativefile.read_text()).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ['emission','TeamMask']];assert len(nodes)==2
namespace={'bpy':bpy,'TEAM':(1,0,0,1)};exec(compile(ast.Module(body=nodes,type_ignores=[]),str(nativefile),'exec'),namespace)
NativeMask=namespace['TeamMask']
cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text());receipts=[]
def pixels(path):
 image=bpy.data.images.load(str(path),check_existing=False);px=np.array(image.pixels[:]).reshape((-1,4));bpy.data.images.remove(image);return px
for key in ['long_kite/chi_rho_gold','almond_kite/chi_rho_gold','almond_kite/chevrons_white']:
 bpy.ops.wm.read_factory_settings(use_empty=True)
 carrier=bpy.data.objects.new('Cataphract_Shield',bpy.data.meshes.new('TestCarrier'));bpy.context.scene.collection.objects.link(carrier)
 objects=append_variant(key,carrier);tint_variant(objects,None);objs=[objects['board'],objects['paint']]
 before={o.name:c.state(o) for o in objs};geo={o.name:c.mesh_hash(o) for o in objs}
 rs.setup_render(cfg,4);sc=bpy.context.scene;sc.render.threads=2;sc.render.use_motion_blur=False
 sc.view_settings.view_transform='Raw';sc.view_settings.look='None'
 points=np.array([v.co[:] for v in objects['board'].data.vertices]);lo,hi=points.min(0),points.max(0)
 center=Vector(((lo[0]+hi[0])/2,0,(lo[2]+hi[2])/2));cam=gk.ensure_camera('Shield_Mask_Regression');gk.aim_camera(cam,center,Vector((0,1,0)),1.52)
 row={'key':key,'views':[]};arrays={}
 for cls,label in [(NativeMask,'stock'),(TeamMask,'alpha_preserved')]:
  mask=cls();mask.apply(objs);path=OUT/(key.replace('/','_')+'_'+label+'.png');gk.render_png(cam,path,(128,192));arrays[label]=pixels(path);mask.restore()
  assert all(c.digest(c.state(o))==c.digest(before[o.name]) and c.mesh_hash(o)==geo[o.name] for o in objs)
  row['views'].append({'path':str(path.relative_to(R)),'sha256':c.sha(path),'kind':label})
  print('## mask proof',key,label,flush=True)
 a,b=arrays['stock'],arrays['alpha_preserved'];old=int(np.count_nonzero((a[:,0]>.5)&(a[:,3]>.5)));new=int(np.count_nonzero((b[:,0]>.5)&(b[:,3]>.5)))
 row.update({'stock_red_pixels':old,'adapter_red_pixels':new,'source_geometry_and_material_slots_restored':True})
 if 'chi_rho' in key:assert new>2000 and new>old*2,(key,old,new)
 else:
  difference=float(np.max(np.abs(a-b)));row['opaque_max_rgba_difference']=difference;assert difference<1e-6,difference
 receipts.append(row)
assert c.sha(nativefile)==nativehash
(HERE/'mask_checks.json').write_text(json.dumps({'native_renderer':str(nativefile.relative_to(R)),'native_renderer_sha256':nativehash,'views':receipts,'coverage':'Rendered proof on isolated rigid shields: transparent Chi-Rho retains team-coloured background; opaque stripe mask unchanged; geometry/material slots restored. Not a complete unit atlas or game check.'},indent=2))
