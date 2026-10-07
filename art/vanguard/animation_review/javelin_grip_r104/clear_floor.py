"""Slide spare shafts along approved axes; leave arm and grip angle fixed."""
import bpy,json,hashlib
from pathlib import Path
from mathutils import Matrix
HERE=Path(__file__).resolve().parent;m=json.loads((HERE/'manifest.json').read_text());assert hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest()==m['sha256'];(HERE/'manifest_unraised.json').write_text(json.dumps(m,indent=2)+'\n')
rig=bpy.data.objects[m['rig']];scene=bpy.context.scene;deltas={}
for n,e in m['mounts'].items():
    if n not in ('Vanguard_Javelin_Left_B','Vanguard_Javelin_Left_C'):continue
    o=bpy.data.objects[n];local=Matrix(e['relative']);delta=0.
    for i in range(313):
        f=1+i*.5;scene.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update();world=rig.matrix_world@rig.pose.bones[e['bone']].matrix@local;axis=world.to_3x3().col[2].normalized();assert axis.z>.1;delta=max(delta,(.065-min((world@v.co).z for v in o.data.vertices))/axis.z)
    delta=max(delta,0);local.translation+=local.to_3x3().col[2].normalized()*delta;o.matrix_basis=Matrix.Translation((0,-rig.pose.bones[e['bone']].length,0))@local;e['relative']=[list(r) for r in local];e['along_haft_floor_raise_m']=delta;deltas[n]=delta
scene.frame_set(1);bpy.context.view_layer.update();out=Path(m['raw_render_root'])/'floor_clear';out.mkdir(exist_ok=False);dest=out/'vanguard_relaxed_javelin3_r104.blend';bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True);m.update(scene=str(dest),sha256=hashlib.sha256(dest.read_bytes()).hexdigest(),raw_render_root=str(out),unraised_source_sha256=m['sha256'],floor_correction=deltas);(HERE/'manifest.json').write_text(json.dumps(m,indent=2)+'\n');print('## R104 axial floor clearance only',deltas,m['sha256'],flush=True)
