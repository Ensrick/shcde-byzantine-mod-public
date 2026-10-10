"""Narrow only the donor's loose upper-sleeve wall; preserve shoulder seam."""
import bpy,sys,json,hashlib,math
from pathlib import Path
from mathutils import Vector
repo=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod');sys.path[:0]=[str(repo/'art/tools'),str(repo/'art/hoplite/sprites'),str(repo/'art/lord/varangian_base')]
import gear_kit as gk,render_sprites as rs,game_team_tint
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False);s=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];source=Path(bpy.data.filepath)
fit=json.loads(Path('C:/CodexArtBackups/lord-varangian/compact_carry_r22/static_v4/fit.json').read_text());assert hashlib.sha256(source.read_bytes()).hexdigest()==fit['candidate_sha256']
ob=bpy.data.objects['Varangian_Armour_Torso'];ob.data=ob.data.copy();ob.data.name='Lord_R22_Tailored_Upper_Sleeves';groups={g.index:g.name for g in ob.vertex_groups};hidden=ob.data.attributes['lord_hidden'];visible={i for p in ob.data.polygons if not hidden.data[p.index].value for i in p.vertices};before=[v.co.copy() for v in ob.data.vertices];changed=[]
for v in ob.data.vertices:
 if v.index not in visible:continue
 w={groups[g.group]:g.weight for g in v.groups};side=max(['l','r'],key=lambda side:w.get('upperarm_'+side,0));weight=w.get('upperarm_'+side,0)
 if weight<=.65:continue
 bone=rig.data.bones['upperarm_'+side];a=rig.matrix_world@bone.head_local;b=rig.matrix_world@bone.tail_local
 p=ob.matrix_world@v.co;axis=b-a;t=max(0,min(1,(p-a).dot(axis)/axis.length_squared));center=a+t*axis
 # Shoulder/neck attachment is fixed; reduction grows toward the sleeve hem.
 blend=max(0,min(1,(weight-.65)/.25))*max(0,min(1,(t-.25)/.45))
 radial=p-center;scale=1-.12*blend;p2=center+radial*scale
 displacement=p2-p
 if displacement.length>.008:p2=p+displacement.normalized()*.008
 if (p2-p).length>1e-8:v.co=ob.matrix_world.inverted()@p2;changed.append(dict(vertex=v.index,delta_mm=(p2-p).length*1000,radial_scale=scale))
assert len(changed)>20,'Empty sleeve region'
bpy.context.view_layer.update();candidate=out/'Lord_Compact_Carry_R22_Fitted.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
(out/'tailor.json').write_text(json.dumps(dict(source=str(source),source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),candidate=str(candidate),candidate_sha256=hashlib.sha256(candidate.read_bytes()).hexdigest(),changed=changed,maximum_displacement_mm=max(x['delta_mm'] for x in changed),scope='Existing visible padded upper sleeves only; original shoulder seam, topology/UV/skinning/materials, restored elbow/forearm surface, body pose, fists, mace and cloak unchanged.'),indent=2));print('## sleeve fit',len(changed),max(x['delta_mm'] for x in changed),flush=True)
cfg=json.loads((repo/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);s.cycles.use_denoising=True;s.render.film_transparent=False;s.render.threads=2
for name,d in [('front',Vector((0,-4,.1))),('quarter',Vector((3,-4,.1))),('side',Vector((4,0,.1))),('other_side',Vector((-4,0,.1)))]:
 cam=gk.ensure_camera('R22 fitted '+name);target=Vector((0,-.03,1.2));cam.location=target+d;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=1.16;gk.render_png(cam,out/(name+'.png'),(720,720))
print('## R22 fitted static preview complete',flush=True)
