"""Full-frame native finite/rig/prop checks. Report contacts without hiding failed attempts."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).absolute().parent))
from common import *
from mathutils import Vector
from mathutils.bvhtree import BVHTree
r=json.loads((OUT/'manifest.json').read_text());assert sha(OUT/r['candidate'])==r['candidate_sha256']
# The approved appearance intentionally masks the underlying peasant torso away.
# Permit an empty evaluated surface only when its actual approved bind geometry and
# complete Mask configuration are identical; all selected equipment/body parts remain mandatory.
def bind_signature(o):
    return dict(vertices=[list(v.co) for v in o.data.vertices],polygons=[list(p.vertices) for p in o.data.polygons],groups=[(g.name,g.index) for g in o.vertex_groups],weights=[[(g.group,g.weight) for g in v.groups] for v in o.data.vertices],masks=[dict(name=m.name,vertex_group=m.vertex_group,invert=m.invert_vertex_group,viewport=m.show_viewport,render=m.show_render) for m in o.modifiers if m.type=='MASK'])
assert sha(r['source'])==r['source_sha256']
bpy.ops.wm.open_mainfile(filepath=r['source'],load_ui=False)
bpy.context.scene.frame_set(25 if ACTION=='climb' else 0)
source_signatures={};source_empties={}
for name in ('Male_Peasant_Body','Male_Peasant_Legs'):
    source_body=bpy.data.objects[name];source_signatures[name]=bind_signature(source_body)
    ev=source_body.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();source_empties[name]=not me.vertices and not me.polygons;ev.to_mesh_clear()
bpy.ops.wm.open_mainfile(filepath=str(OUT/r['candidate']),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];bones=list(rig.pose.bones)
assert len(bones)==65
fingers=[b for b in bones if b.name.startswith(('index','middle','pinky','ring','thumb'))];assert len(fingers)==40
lengths={b.name:b.bone.length for b in bones};base={b.name:tuple(b.matrix_basis) for b in fingers}
props=[bpy.data.objects[n] for n in ('Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield')]
if ACTION=='arrow':props += [bpy.data.objects['Overnight arrow shaft'],bpy.data.objects['Overnight arrow fletching']]
for name,signature in source_signatures.items():assert bind_signature(bpy.data.objects[name])==signature,('Underlying body bind/masks changed',name)
body=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o not in props and ('Armour' in o.name or 'Helmet' in o.name or o.name in ('CC0_Head_Only','Male_Peasant_Arms','Male_Peasant_Body','Male_Peasant_Legs'))]
if ACTION=='climb':body.append(bpy.data.objects['Overnight ladder preview only'])
assert body
issues=[];mins={o.name:100 for o in props};maxfinger=0
def mesh(o,dg):
    e=o.evaluated_get(dg);me=e.to_mesh();me.calc_loop_triangles();v=[e.matrix_world@p.co for p in me.vertices];tri=[tuple(t.vertices) for t in me.loop_triangles];e.to_mesh_clear()
    if not v and not tri and source_empties.get(o.name,False):return None
    assert v and tri and all(math.isfinite(x) for p in v for x in p),o.name
    bounds=([min(p[i] for p in v) for i in range(3)],[max(p[i] for p in v) for i in range(3)])
    return v,tri,bounds
for f in range(r['frames'][1]+1):
    sc.frame_set(f);dg=bpy.context.evaluated_depsgraph_get()
    for b in bones:
        assert abs(b.bone.length-lengths[b.name])<1e-9
        assert all(math.isfinite(x) for row in b.matrix for x in row)
    if ACTION=='climb':
        for b in fingers:maxfinger=max(maxfinger,max(abs(x-y) for ra,rb in zip(b.matrix_basis,base[b.name]) for x,y in zip(ra,rb)))
    surfaces={o.name:data for o in body if (data:=mesh(o,dg)) is not None}
    for prop in props:
        if ACTION=='arrow' and f<2 and 'arrow' in prop.name.lower():continue
        v,tri,bounds=mesh(prop,dg);low=bounds[0][2];mins[prop.name]=min(mins[prop.name],low)
        if ACTION!='climb' and low<-.008:issues.append(dict(frame=f,prop=prop.name,type='floor',minimum_z=low))
        for name,(bv,bt,bb) in surfaces.items():
            # Blade/palm and shield/forearm attachments are intentional; arrow embeds in torso.
            if name=='Male_Peasant_Arms' and prop in props[:2]:continue
            if 'arrow' in prop.name.lower() and name in ('Varangian_Armour_Torso','Varangian_Armour_BG','Male_Peasant_Body'):continue
            if any(bounds[1][i]<bb[0][i] or bb[1][i]<bounds[0][i] for i in range(3)):continue
            if BVHTree.FromPolygons(v,tri,all_triangles=True).overlap(BVHTree.FromPolygons(bv,bt,all_triangles=True)):
                issues.append(dict(frame=f,prop=prop.name,type='surface_intersection',body=name))
    if f%30==0:print('NATIVE_CHECK',ACTION,f,flush=True)
assert maxfinger<1e-5,'Climb original finger basis changed'
record('native_checks.json',dict(candidate_sha256=r['candidate_sha256'],frames=r['frames'],frame_count=r['frames'][1]+1,original_bone_count=65,original_finger_count=40,bone_lengths_unchanged=True,max_finger_basis_error=maxfinger if ACTION=='climb' else None,equipment_actual_surface_test=True,body_meshes=list(surfaces),approved_hidden_body_empties=source_empties,approved_hidden_body_bind_masks_identical=True,minimum_prop_z=mins,issues=issues,geometry_clear=not issues,author_review='pending',limits='Per-frame evaluated prop triangles/body surfaces plus finite bones. Actual clothed torso and legs are in Armour BG/Torso surfaces. Intentional arm/grasp and arrow-torso embedding excluded. Does not certify anatomy, cloth intersections, source intent or loop continuity. Original death body/cloth inherited only by complete curve preservation receipt.'))
print('CHECKS_RECORDED',len(issues),flush=True)
if ACTION=='climb' and r.get('cloth')!='pending':
    import runpy
    runpy.run_path(str(H/'cloth_checks.py'),run_name='__main__')
    runpy.run_path(str(H/'pin_anchor_checks.py'),run_name='__main__')
