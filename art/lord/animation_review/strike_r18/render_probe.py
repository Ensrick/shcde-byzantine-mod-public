"""Private full-material spatial inspection, never candidate approval."""
from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('rows=[]\nfor phase')[0],str(p),'exec'))
data=json.loads((OUT/'probe.json').read_text())
sys.path.insert(0,str(ART/'hoplite/sprites'))
import render_sprites as rs
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text())
rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)}
exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns)
ns['tint']()
cam=gk.ensure_camera('Lord R18 spatial diagnosis')
views={'front':(0,-6,1.7),'side':(-6,0,1.7),'rear':(0,6,1.7),'quarter':(-4,-6,1.7)}
for row in data:
 if row['phase'] not in (0,40,70,100):continue
 u=row['phase']/100;body_at(s5((u-.20)/.80));v=np.array(row['values'])
 for i,s in enumerate('lr'):models[s].apply(v[7*i:7*i+7])
 weapon.matrix_world=Matrix(row['weapon_world']);bpy.context.view_layer.update()
 chest=rig.pose.bones['spine_03'].matrix
 delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted()
 center=bindings.forward_height(rig.matrix_world@chest.translation)
 center0=bindings.forward_height(rig.matrix_world@sourceChest.translation)
 sourceCape.matrix_world=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-center0)@capeW
 for name,loc in views.items():
  cam.location=loc;cam.rotation_euler=(Vector((0,0,1.25))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1
  path=OUT/'spatial'/f'{name}_{row["phase"]:03d}.png';path.parent.mkdir(exist_ok=True)
  gk.render_png(cam,path,(384,512));print('## spatial',name,row['phase'],row['status'],flush=True)
