"""Recover only actually recorded dense18 R36 cloth; no solve, filtering, or closure.

Requires separate immutable DENSE18_INTERRUPTION.json pinning checkpoint SHA.
Original1073-vertex recovery recipe remains frozen and cannot consume dense data."""
import bpy, sys, json, hashlib
from pathlib import Path
import numpy as np

OWN=Path(__file__).resolve().parent;REPO=OWN.parents[3]
sys.path[:0]=[str(REPO/'art/tools'),str(REPO/'art/reference_workflow/checks')]
import gear_kit as gk,compare_preservation as cp
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
source=Path(bpy.data.filepath);SOURCE_SHA='5cb2f6f0f20a20b11ae9daa0dc6070066196f43e35075b64737ecedd3a760fe4'
assert sha(source)==SOURCE_SHA
import argparse
parser=argparse.ArgumentParser()
parser.add_argument('--native-root',type=Path,required=True)
parser.add_argument('--input-root',type=Path,required=True)
parser.add_argument('--incident',type=Path,required=True)
parser.add_argument('--out',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root=Path('C:/CodexArtBackups/lord-varangian/walk_cloak_r36')
native,input_root,out=args.native_root,args.input_root,args.out
for q in (native,input_root,out,args.incident):
    assert q.resolve().is_relative_to(root.resolve()), 'Recovery stays in ownedexternalR36root'
out.mkdir(exist_ok=False)
incident=json.loads((args.incident).read_text())
assert sha(native/'checkpoint.npz')==incident['checkpoint_sha256']
raw=np.load(native/'checkpoint.npz')['positions'];a=np.load(input_root/'input.npz')
assert raw.ndim==3 and raw.shape[1:]==(1554,3) and len(raw)>=121 and np.isfinite(raw).all()
end=((len(raw)-1)//120)*120;begin=end-120
assert begin>=0 and end<len(raw), 'Need a complete actual cycle'
assert a['positions'].shape==(1554,3) and a['faces'].shape==(1476,4)
assert int(np.load(native/'checkpoint.npz')['frame'])==len(raw)-1
selected=raw[begin:end+1];assert len(selected)==121
setup=json.loads((native/'setup.json').read_text());assert setup['input_sha256']==sha(input_root/'input.npz') and setup['source_sha256']==SOURCE_SHA
phases=json.loads((native/'source_actor_phases.json').read_text());expected=phases['hashes'];visible=phases['visible']
s=bpy.context.scene
def actor_hash():
    h=hashlib.sha256()
    for n in visible:
        v,t=gk.world_mesh(bpy.data.objects[n]);h.update(n.encode());h.update(v.tobytes());h.update(t.tobytes())
    for ob in sorted((o for o in bpy.data.objects if o.type=='ARMATURE'),key=lambda o:o.name):
        h.update(ob.name.encode());h.update(np.asarray(ob.matrix_world).tobytes())
        for b in ob.pose.bones:h.update(b.name.encode());h.update(np.asarray(b.matrix).tobytes())
    return h.hexdigest()
for i in range(121):
    s.frame_set(240+i);bpy.context.view_layer.update();assert actor_hash()==expected[i],('Fresh source differs',i)
print('## R36 fresh original121 poses match actual recorded source',flush=True)
old=bpy.data.objects['Lord_R25_Native_Cape_Replay']
mesh=bpy.data.meshes.new('R36 exact native cloth replay');mesh.from_pydata(raw[begin].tolist(),[],a['faces'].tolist());mesh.update()
mesh.materials.append(old.data.materials[0]);uv=mesh.uv_layers.new(name=old.data.uv_layers.active.name)
for d,q in zip(uv.data,a['uv']):d.uv=q
for p in mesh.polygons:p.use_smooth=True
ob=bpy.data.objects.new('Lord_R36_Native_Cape_Replay',mesh);s.collection.objects.link(ob)
ob['team_colour_primary']=True;ob['raw_native_cloth']=True;ob.shape_key_add(name='Basis')
for i,v in enumerate(selected):
    key=ob.shape_key_add(name=f'Native phase{i}');key.data.foreach_set('co',v.ravel())
    for f,val in ((239+i,0.),(240+i,1.),(241+i,0.)):key.value=val;key.keyframe_insert('value',frame=f)
for fc in cp.action_curves(mesh.shape_keys.animation_data.action):
    for k in fc.keyframe_points:k.interpolation='LINEAR'
solid=ob.modifiers.new('R36 two millimetre wool','SOLIDIFY');solid.thickness=.002;solid.offset=0
np.savez_compressed(out/'native_samples.npz',positions=raw,review_positions=selected,faces=a['faces'],pins=a['pins'],frames=np.arange(len(raw)))
s.frame_set(240);bpy.context.view_layer.update();bpy.context.preferences.filepaths.save_version=0
candidate=out/'Lord_R36_Cloaked_Walk.blend';bpy.ops.wm.save_as_mainfile(filepath=str(candidate),compress=True)
report={'status':'EXACT RECORDED CYCLE RECOVERED; SAVED/VISUAL QA PENDING; LOOP OPEN',
    'source':str(source),'source_sha256':SOURCE_SHA,'candidate':str(candidate),'candidate_sha256':sha(candidate),
    'native_samples_sha256':sha(out/'native_samples.npz'),'native_steps':len(raw),'warmup_frames':begin,
    'native_review_frames':[begin,end],'review_frames':[240,360],'fps':60,'replay_object':ob.name,
    'replay_mesh':mesh.name,'replay_key':mesh.shape_keys.name,'replay_action':mesh.shape_keys.animation_data.action.name,
    'review_wrap_gap_m':float(np.linalg.norm(raw[end]-raw[begin],axis=1).max()),'synthetic_closure':False,
    'interruption_sha256':sha(args.incident),'checkpoint_sha256':sha(native/'checkpoint.npz'),
    'setup_sha256':sha(native/'setup.json'),'input_sha256':sha(input_root/'input.npz'),
    'source121_phase_hashes_persisted':True,'actor_fresh121_comparison':'EXACT',
    'no_actor_pose_changes':True,'native_resimulation':False,'recipe_sha256':sha(__file__),
    'author_review':'PENDING','export_ready':False,'installed':False}
(out/'build.json').write_text(json.dumps(report,indent=2));print('## R36 recovery saved',report['candidate_sha256'],flush=True)
