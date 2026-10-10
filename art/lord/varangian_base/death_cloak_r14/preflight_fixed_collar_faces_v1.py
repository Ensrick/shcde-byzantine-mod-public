"""All fully fixed raw collar triangles must clear body/gear before rigid pins."""
import bpy,sys,json,numpy as np,hashlib
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
folder=Path(sys.argv[-1]);assert not folder.exists();folder.mkdir(parents=True)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins={v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0};assert len(pins)==120
for ob in bpy.context.scene.objects:
    for mod in ob.modifiers:
        if mod.type=='CLOTH':mod.show_viewport=False
protected=[ob for ob in bpy.context.scene.objects if ob.type=='MESH' and (not ob.hide_render or ob.name=='R14 thin helmet guard') and ob.name not in ['Lord_R11_Continuous_Cloak','Lord_R14_Unified_Native_Cloth']]
bad=[];count=None
for step in range(649):
    f=120+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update()
    q,t=gk.world_mesh(cloth);fixed=np.array([face for face in t if set(face)<=pins]);assert len(fixed)>0
    if count is None:count=len(fixed)
    tree=BVHTree.FromPolygons(q.tolist(),fixed.tolist(),all_triangles=True)
    hits={}
    for ob in protected:
        _,tri=gk.world_mesh(ob)
        if len(tri):
            pairs=tree.overlap(gk.world_bvh(ob))
            if pairs:hits[ob.name]=len(pairs)
    if hits:bad.append(dict(frame=f,contacts=hits))
    if step%100==0:print('## Fully fixed collar faces',step,'bad poses',len(bad),flush=True)
record=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,pins=120,
 fully_fixed_triangles=count,unsafe=bad,pass_raw_fixed_faces=not bad,physics=False,original_file_saved=False,
 scope='Feasibility of exact120 original attachment targets, tested on every fully pinned raw face against actual body/gear and sole helmet envelope. Necessary input gate only, not thickness/physical/visual acceptance; full2mm shell gates remain.')
(folder/'preflight.json').write_text(json.dumps(record,indent=2));print('## Fixed collar input result',not bad,flush=True)
assert not bad,'Fully fixed faces cross protected surfaces; rigid native test forbidden.'
