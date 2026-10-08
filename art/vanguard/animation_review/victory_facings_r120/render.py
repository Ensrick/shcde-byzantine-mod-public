"""Approved celebration, eight native facings; preview only, never saves scene."""
import bpy,json,sys,math,hashlib,ast
import numpy as np
from pathlib import Path
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites'),str(REPO/'runtime/preview/tools')]
import anim_cookbook as ac,render_sprites as rs
# The production renderer invokes main() unconditionally; importing it runs its
# CLI. Load only its implemented geometry definitions, without that entrypoint.
geometry_source=REPO/'runtime/preview/tools/render_unit_sprites.py'
tree=ast.parse(geometry_source.read_text())
defs=ast.Module(body=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ('render_collections','Geometry')],type_ignores=[])
exec(compile(defs,str(geometry_source),'exec'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
m=json.loads((HERE.parent/'victory_shield_r119/manifest.json').read_text())
assert sha(m['scene'])==m['sha256']
bpy.ops.wm.open_mainfile(filepath=m['scene'])
scene=bpy.context.scene;rig=bpy.data.objects[m['rig']];ac.play(rig,bpy.data.actions[m['action']])
cfgpath=REPO/'art/hoplite/sprites/sprite_config.json';cfg=json.loads(cfgpath.read_text())
rs.setup_render(cfg,8);scene.render.use_motion_blur=False;scene.render.use_border=False;bpy.context.view_layer.material_override=None
cam=rs.Camera(cfg);lights=rs.setup_lights(cfg,cfg['lighting']['preset'])
bpy.data.objects['Ground'].hide_render=True
root=Path('D:/Codex-art-work/shcde-byzantine-mod/vanguard-victory-facings-r120');root.mkdir(parents=True,exist_ok=True)
out=root/'raw';out.mkdir(exist_ok=True);assert not list(out.glob('*.png'))
# Reuse the implemented shadow projection, but scope its meshes to the active
# scene. R118 demonstrated why an unlinked datablock must not count as geometry.
class ActiveGeometry(Geometry):
 def meshes(self):
  objs=[o for o in scene.objects if o.type=='MESH' and not o.hide_render and any(c in self.collections for c in o.users_collection)]
  return objs,[o for o in objs if not any(o.name.startswith(e) for e in self.exclude)]
geo=ActiveGeometry(cfg,cam,('Vanguard_Javelin','Vanguard_Death_Javelin','Vanguard_Death_Spare','Vanguard_Death_Blood'))
table=bpy.data.objects['Shared_Humanoid_Height'];rows=[]
for f in range(1,85,2):
 scene.frame_set(f)
 for facing in range(8):
  table.rotation_euler.z=math.radians((3-facing)*45);bpy.context.view_layer.update()
  key=f'p{f:03d}_d{facing}';rec=geo.frame(key,out)
  assert rec['rendered_objects']>10 and rec['shadow_triangles']>0
  a,b,c,d=rec['bounds_px'];assert min(a,b)>2 and max(c,d)<382,(key,rec)
  scene.render.filepath=str(out/f'{key}.png');bpy.ops.render.render(write_still=True)
  rows.append({'key':key,'frame':f,'facing':facing,'image':key+'.png',**rec})
 print('R120 eight facings rendered at frame',f,flush=True)
report={'schema':'vanguard_celebration_facing_review/1','state':'PROPOSED facing review from3D-approved R119','scene':m['scene'],'sha256':m['sha256'],'source_commit':'0bb8bc0a','rig':m['rig'],'action':m['action'],'root':str(root),'config':str(cfgpath.relative_to(REPO)).replace('\\','/'),'config_sha256':sha(cfgpath),'camera':cam.info(),'lighting':lights,'samples':8,'source_fps':24,'preview_fps':12,'frames':list(range(1,85,2)),'facings':list(range(8)),'shadow':cfg['shadow'],'rows':rows,'limits':'Offline facing diagnostic; no native66-to70 migration, team-mask pass, atlas packing, installation, idle transition or Cheer routing. Existing red materials and exact source body/weapon action.'}
(HERE/'render_receipt.json').write_text(json.dumps(report,indent=2)+'\n')
assert sha(m['scene'])==m['sha256']
print('R120 complete:336 frozen-source facing phases; no scene save',flush=True)
