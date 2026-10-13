"""Read-only four-angle input stills; no actor or native scene saves."""
import bpy,sys,json,hashlib
from pathlib import Path
import numpy as np
from mathutils import Vector
REPO=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod')
OWN=Path(__file__).resolve().parent
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/hoplite/sprites'),str(REPO/'art/lord/varangian_base'),str(OWN/'material_review')]
import gear_kit as gk,render_sprites as rs,game_team_tint,cloth_preview
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
assert sha(bpy.data.filepath)=='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
out=Path(sys.argv[-1]);out.mkdir(parents=True,exist_ok=False)
path=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/native_v6/initial.npz');d=np.load(path)
sample=np.load(Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r35/checkpoint_v6_sample.npz'));d=dict(d);d['positions']=sample['positions'];s=bpy.context.scene;s.frame_set(240+int(sample['frame'])%120);bpy.context.view_layer.update()
old=bpy.data.objects['Lord_R25_Native_Cape_Replay']
mesh=bpy.data.meshes.new('R35 input inspection only');mesh.from_pydata(d['positions'].tolist(),[],d['faces'].tolist());mesh.update();mesh.materials.append(old.data.materials[0])
uv=mesh.uv_layers.new(name=old.data.uv_layers.active.name)
for p in mesh.polygons:p.use_smooth=True
for q,p in zip(uv.data,d['uv']):q.uv=p
ob=bpy.data.objects.new('Lord_R35_Input_Inspection_Only',mesh);s.collection.objects.link(ob)
slot=ob.material_slots[0];material=slot.material
cfg=json.loads((REPO/'art/hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,16);rs.setup_lights(cfg,cfg['lighting']['preset']);game_team_tint.apply(1);slot.link='DATA';slot.material=material;cloth_preview.apply([ob.name],player=1)
s.render.film_transparent=False;s.render.threads_mode='FIXED';s.render.threads=2;s.cycles.use_denoising=True
views={'quarter':(3,-4,.1),'rear':(0,4,.1)}
for name,v in views.items():
    camera=gk.ensure_camera('R35 input '+name);target=Vector((0,-.04,1.02));camera.location=target+Vector(v);camera.rotation_euler=(target-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=2.05
    gk.render_png(camera,out/(name+'.png'),(400,480))
print('## R35 input inspection complete; no saves',flush=True)
