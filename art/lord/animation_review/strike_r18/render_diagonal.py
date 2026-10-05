"""Render the equipped diagonal endpoint before committing to a full bake."""
from pathlib import Path
p=Path(__file__).with_name('shoulder_girdle.py')
exec(compile(p.read_text().split('\nrecords=[];seed=')[0],str(p),'exec'))
row=json.loads(Path('D:/CodexArtBackups/lord-attack-r18/diagonal_recorded/probe.json').read_text())[-1];assert row['status']=='PASS'
body_at(row['body_phase']);x=np.array(row['values'])
for s in 'lr':rig.pose.bones['clavicle_'+s].matrix_basis=Matrix(row['clavicle_basis'][s])
for i,s in enumerate('lr'):models[s].apply(x[7*i:7*i+7])
sockets['r'][2]=originalSockets['r'][2]-.04;weapon.matrix_world=Matrix(row['weapon_world']);bpy.context.view_layer.update();guard.structural();equipped_observation(observe(weapon.matrix_world.copy()))
chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted();center=bindings.forward_height(rig.matrix_world@chest.translation);sourceCape.matrix_world=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-anchor0)@capeW
for n,visibility in sourceObjects.items():bpy.data.objects[n].hide_viewport=visibility
sys.path.insert(0,str(ART/'hoplite/sprites'));import render_sprites as rs
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R18 forward cut inspection');target=Path('D:/CodexArtBackups/lord-attack-r18/diagonal_recorded/spatial');target.mkdir(exist_ok=True)
for name,loc in {'front':(0,-6,1.7),'quarter':(-4,-6,1.7),'side':(-6,0,1.7),'opposite':(4,-6,1.7),'rear':(0,6,1.7)}.items():
 cam.location=loc;cam.rotation_euler=(Vector((0,0,1.3))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1;gk.render_png(cam,target/f'{name}.png',(384,512));print('## diagonal endpoint render',name,flush=True)
assert sha(sourcePath)==SOURCE
