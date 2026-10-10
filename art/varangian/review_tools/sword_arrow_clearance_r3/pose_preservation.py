"""Stream exact evaluated pose/mesh fingerprints without retaining huge frame banks."""
import bpy,sys,json,hashlib,array
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
r=json.loads((OUT/'manifest.json').read_text());assert sha(SOURCE)==SOURCE_SHA and sha(OUT/r['candidate'])==r['candidate_sha256']
frames=[0,2,24,54,162]
def fingerprint(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False);sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];results=[]
    meshes=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and not o.name.startswith(('Overnight melee','Overnight arrow'))]
    names=sorted(o.name for o in meshes)
    for f in frames:
        sc.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();h=hashlib.sha256()
        def add(values):h.update(array.array('f',values).tobytes())
        add(x for row in rig.matrix_world for x in row)
        for b in rig.pose.bones:add(x for row in b.matrix for x in row)
        for o in sorted(meshes,key=lambda o:o.name):
            e=o.evaluated_get(dg);m=e.to_mesh();h.update(o.name.encode());add(x for row in e.matrix_world for x in row)
            co=array.array('f',[0])*len(m.vertices)*3;m.vertices.foreach_get('co',co);h.update(co.tobytes());e.to_mesh_clear()
        results.append(h.hexdigest())
        if f%40==0:print('POSE_HASH',path.name,f,flush=True)
    return names,results
a,ah=fingerprint(SOURCE);b,bh=fingerprint(OUT/r['candidate'])
record('pose_preservation.json',{'source_sha256':SOURCE_SHA,'candidate_sha256':r['candidate_sha256'],'frames':frames,'body_native_bones':65,'source_mesh_names':a,'candidate_mesh_names':b,'source_frame_fingerprints':ah,'candidate_frame_fingerprints':bh,'passed':a==b and ah==bh,'scope':'Exact float32 evaluated original pose matrices and complete displayed non-arrow/non-blood mesh coordinates/transforms at five start/appearance/impact/settling/end phases, including garment shape-key binding. Complement to full original action-curve and mesh preservation; not all-frame pose comparison or a new physics solve/collision-free claim.'})
assert a==b and ah==bh,'Approved source evaluated pose/cloth/gear changed'
print('POSE_AND_DISPLAY_PRESERVED')
