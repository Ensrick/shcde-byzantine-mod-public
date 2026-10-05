"""Private shoulder-girdle pose review with source production materials."""
from pathlib import Path
script=Path(__file__).with_name('shoulder_girdle.py')
exec(compile(script.read_text().split('\nrecords=[];seed=')[0],str(script),'exec'))
data=json.loads((OUT/'probe.json').read_text())
sys.path.insert(0,str(ART/'hoplite/sprites'));import render_sprites as rs
cfg=json.loads((ART/'hoplite/sprites/sprite_config.json').read_text());rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
hp=ART/'lord/model_edits/hammered_helmet_r37.py';ns={'__file__':str(hp)};exec(compile(hp.read_text().split("if MODE=='build':")[0],str(hp),'exec'),ns);ns['tint']()
cam=gk.ensure_camera('Lord R18 shoulder-girdle pose inspection')
views={'quarter':(-4,-6,1.7),'opposite':(4,-6,1.7),'side':(-6,0,1.7),'rear':(0,6,1.7)}
report=[]
local=np.array([v.co[:] for v in weapon.data.vertices]);head=Vector(local[local[:,2]>np.quantile(local[:,2],.9)].mean(axis=0))
for row in data:
 u=row['phase']/100;body_at(s5((u-.15)/.85));values=np.array(row['values'])
 for s in 'lr':rig.pose.bones['clavicle_'+s].matrix=Matrix(row['girdle_matrices'][s])
 for i,s in enumerate('lr'):models[s].apply(values[i*7:i*7+7])
 weapon.matrix_world=Matrix(row['weapon_world']);bpy.context.view_layer.update()
 chest=rig.pose.bones['spine_03'].matrix;delta=chest.to_quaternion()@sourceChest.to_quaternion().inverted();center=bindings.forward_height(rig.matrix_world@chest.translation)
 sourceCape.matrix_world=Matrix.Translation(center)@delta.to_matrix().to_4x4()@Matrix.Translation(-anchor0)@capeW
 report.append(dict(phase=row['phase'],head=list(weapon.matrix_world@head),status=row['status']))
 for name,loc in views.items():
  cam.location=loc;cam.rotation_euler=(Vector((0,0,1.30))-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=3.1
  out=OUT/'spatial'/f'{name}_{row["phase"]:03d}.png';out.parent.mkdir(exist_ok=True);gk.render_png(cam,out,(384,512));print('## girdle pose',name,row['phase'],row['status'],flush=True)
(OUT/'head_travel.json').write_text(json.dumps(report,indent=2))
