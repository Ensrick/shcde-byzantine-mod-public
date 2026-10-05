"""Inspect actual chain scales/shear; locked local scale is not global proof."""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent;data=json.loads((ROOT/'targets_shoulder.json').read_text());samples=[]
for frame in [0,44]:
 scene.frame_set(frame);bpy.context.view_layer.update();bones=['spine_03','clavicle_l','clavicle_r']+[n for s in 'lr' for n in data['frames'][frame]['arms'][s]['setup']['names'].values()]
 for n in bones:
  pb=rig.pose.bones[n];a=np.array(pb.matrix.to_3x3());samples.append({'frame':frame,'bone':n,'singular_values':np.linalg.svd(a,compute_uv=False).tolist(),'scale':list(pb.matrix.to_scale()),'inherit_scale':pb.bone.inherit_scale})
(ROOT/'parent_scale_audit.json').write_text(json.dumps({'scene_sha256':sha(bpy.data.filepath),'samples':samples},indent=2));print('## Parent scale audit',json.dumps([r for r in samples if max(r['singular_values'])-min(r['singular_values'])>1e-4]),flush=True)
