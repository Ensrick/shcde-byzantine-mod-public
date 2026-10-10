"""Reopen actual source and test proposed3D rest including2mm display shell."""
import bpy,json,sys,hashlib,numpy as np
from pathlib import Path
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(sys.argv[-1]);data=np.load(folder/'rest_fit.npz');q=data['positions'];source=bpy.data.objects['Lord_R14_Unified_Native_Cloth']
for ob in bpy.context.scene.objects:
    for m in ob.modifiers:
        if m.type=='CLOTH':m.show_viewport=m.show_render=False
bpy.context.scene.frame_set(120);bpy.context.view_layer.update();v,t=gk.world_mesh(source);assert np.array_equal(v,data['original']) and np.array_equal(t,data['triangles'])
assert np.array_equal(q[data['pins']],v[data['pins']]) and np.array_equal(q[1491:],v[1491:]) and np.linalg.norm(q-v,axis=1).max()<=.03
source.hide_render=True;mesh=source.data.copy();ob=bpy.data.objects.new('R14 fitted initial rest3D only',mesh);bpy.context.scene.collection.objects.link(ob);ob.shape_key_clear();mesh.vertices.foreach_set('co',q.ravel());mesh.update()
solid=ob.modifiers.new('Actual2mm cloak shell','SOLIDIFY');solid.thickness=.002;solid.offset=0
bpy.context.view_layer.update();tree=gk.world_bvh(ob);hits={}
for body in bpy.context.scene.objects:
    if body.type!='MESH' or body.hide_render or body==ob:continue
    vv,tt=gk.world_mesh(body)
    if not len(tt):continue
    pairs=tree.overlap(gk.world_bvh(body))
    if pairs:hits[body.name]=len(pairs)
values,triangles=gk.world_mesh(ob)
result=dict(pass_shell=not hits,contacts=hits,minimum_z_m=float(values[:,2].min()),anchors_exact=True,lower_cape_exact=True,
    maximum_rest_change_m=float(np.linalg.norm(q-v,axis=1).max()),vertices=len(q),source_setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),
    rest_sha256=hashlib.sha256((folder/'rest_fit.npz').read_bytes()).hexdigest(),
    scope='Actual proposed initial3D rest with2mm Solidify shell versus all displayed body/gear; unchanged120 anchors and lower cape. No native fall/self-contact/preservation/author approval claim.')
(folder/'initial_shell_audit.json').write_text(json.dumps(result,indent=2))
if not hits:
    bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Lord_Initial_Rest_Fit.blend'),compress=True)
    (folder/'report.json').write_text(json.dumps(dict(candidate_sha256=hashlib.sha256((folder/'Lord_Initial_Rest_Fit.blend').read_bytes()).hexdigest(),review_frames=[120,120],fps=60,scope='One fitted initial rest only, not complete death animation'),indent=2))
print('## Fitted initial shell audit',json.dumps(result),flush=True)
