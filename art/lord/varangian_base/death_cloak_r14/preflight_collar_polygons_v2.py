"""Use fully fixed original polygons, not triangles with a free fourth corner."""
import bpy,sys,json,hashlib,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
here=Path(__file__).parent;sys.path.insert(0,str(here.parents[2]/'tools'))
import gear_kit as gk
mode=sys.argv[-2];assert mode in ['all120','shoulder43']
folder=Path(sys.argv[-1]);assert not folder.exists();folder.mkdir(parents=True)
cloth=bpy.data.objects['Lord_R14_Unified_Native_Cloth'];cl=next(m for m in cloth.modifiers if m.type=='CLOTH');group=cloth.vertex_groups[cl.settings.vertex_group_mass]
pins={v.index for v in cloth.data.vertices for g in v.groups if g.group==group.index and g.weight>0};assert len(pins)==120
neck=set(json.loads((folder.parent/'unified_guard_v1/anatomical_collar_preflight_v2.json').read_text())['safe_indices']['neck_01'])
if mode=='shoulder43':pins-=neck;assert len(pins)==43
fixed=[list(p.vertices) for p in cloth.data.polygons if set(p.vertices)<=pins]
for ob in bpy.context.scene.objects:
    for mod in ob.modifiers:
        if mod.type=='CLOTH':mod.show_viewport=False
protected=[ob for ob in bpy.context.scene.objects if ob.type=='MESH' and (not ob.hide_render or ob.name=='R14 thin helmet guard') and ob.name not in ['Lord_R11_Continuous_Cloak','Lord_R14_Unified_Native_Cloth']]
bad=[]
for step in range(649):
    f=120+step/2;bpy.context.scene.frame_set(int(f),subframe=f-int(f));bpy.context.view_layer.update();q,_=gk.world_mesh(cloth)
    if fixed:
        tree=BVHTree.FromPolygons(q.tolist(),fixed)
        hits={}
        for ob in protected:
            _,tri=gk.world_mesh(ob)
            if len(tri):
                pairs=tree.overlap(gk.world_bvh(ob))
                if pairs:hits[ob.name]=len(pairs)
        if hits:bad.append(dict(frame=f,contacts=hits))
    if step%100==0:print('## Fixed original collar polygons',mode,step,'bad',len(bad),flush=True)
record=dict(setup_sha256=hashlib.sha256(Path(bpy.data.filepath).read_bytes()).hexdigest(),samples=649,pins=sorted(pins),
 fully_fixed_polygons=len(fixed),unsafe=bad,pass_fixed_polygons=not bad,physics=False,original_file_saved=False,
 scope='All original polygons whose entire boundary is selected as fixed. No assumed diagonal in mixed/free quads. Empty fixed-face set is only absence of this specific overconstraint; all native/shell/body/floor/visual gates still required.')
(folder/'preflight.json').write_text(json.dumps(record,indent=2));print('## Fixed collar polygon input result',mode,len(fixed),not bad,flush=True)
