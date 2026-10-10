"""Actual rigid arrow surface placement; body and cloth actions remain immutable."""
import bpy,sys,math,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
assert sha(SOURCE)==SOURCE_SHA and sha(OLD)==OLD_SHA

def surface(o):
    e=o.evaluated_get(bpy.context.evaluated_depsgraph_get());m=e.to_mesh();m.calc_loop_triangles()
    v=[e.matrix_world@p.co for p in m.vertices];t=[tuple(p.vertices) for p in m.loop_triangles];e.to_mesh_clear()
    assert v and t,o.name
    return shape(v,t)
def shape(v,t):
    return {'v':v,'t':t,'lo':[min(p[i] for p in v) for i in range(3)],'hi':[max(p[i] for p in v) for i in range(3)],'tree':None}
def hit(a,b):
    if any(a['hi'][i]<b['lo'][i] or b['hi'][i]<a['lo'][i] for i in range(3)):return 0
    for q in (a,b):
        if q['tree'] is None:q['tree']=BVHTree.FromPolygons(q['v'],q['t'],all_triangles=True)
    return len(a['tree'].overlap(b['tree']))
names=['Varangian_Core_sword_shield_Weapon','Varangian_Core_sword_shield_Shield','Male_Peasant_Arms','CC0_Head_Only','Varangian_Helmet_Steel','Varangian_Helmet_Silver','Varangian_Helmet_Gold','Varangian_Helmet_Mail','Varangian_Helmet_Coif']
bpy.ops.wm.open_mainfile(filepath=str(OLD),load_ui=False)
sc=bpy.context.scene;arrow=bpy.data.objects['Overnight arrow shaft'];wing=bpy.data.objects['Overnight arrow fletching']
sc.frame_set(2);bpy.context.view_layer.update()
inv=arrow.matrix_world.inverted();local=[]
for obj in (arrow,wing):
    a=surface(obj);local.append(([inv@p for p in a['v']],a['t'],obj.name))
red=[]
for f in (24,25,26,48,54,72,100,132,162):
    sc.frame_set(f)
    for obj in (arrow,wing):
        a=surface(obj)
        for n in names[:2]:
            pairs=hit(a,surface(bpy.data.objects[n]))
            if pairs:red.append({'frame':f,'arrow':obj.name,'gear':n,'triangle_pairs':pairs})
assert red,'Old arrow must fail actual gear regression before repair'
record('baseline_red.json',{'source_sha256':OLD_SHA,'actual_triangle_contacts':red,'sampled_frames':[24,25,26,48,54,72,100,132,162],'passed_expected_failure':True})

bpy.ops.wm.open_mainfile(filepath=str(SOURCE),load_ui=False)
sc=bpy.context.scene;rig=bpy.data.objects['Shared_Humanoid_CC0_Rig']
blood=[o.name for o in sc.objects if o.name.startswith('Overnight melee')]
for n in blood:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
# Recreate exact old arrow mesh/material datablocks using linked-library append.
with bpy.data.libraries.load(str(OLD),link=False) as (a,b):b.objects=['Overnight arrow shaft','Overnight arrow fletching']
arrow,wing=b.objects
for obj in (arrow,wing):sc.collection.objects.link(obj)
arrow.parent=rig;arrow.parent_type='BONE';arrow.parent_bone='spine_03';arrow.matrix_parent_inverse=Matrix.Identity(4)
sc.frame_set(2);bpy.context.view_layer.update()
parent=arrow.matrix_world@arrow.matrix_basis.inverted();parent_inv=parent.inverted()
torso=bpy.data.objects['Varangian_Armour_Torso'];a=surface(torso)
record('intake.json',{'source_sha256':SOURCE_SHA,'failed_arrow_sha256':OLD_SHA,'blood_objects_removed':blood,'rig':rig.name,'torso_bounds':[a['lo'],a['hi']],'spine_head':list(rig.matrix_world@rig.pose.bones['spine_03'].head),'arrow_local_bounds':[[min(p[i] for p,t,n in local for p in p) for i in range(3)]],'allowed_changes':'Arrow placement only; remove melee blood objects; retain original actions, mesh datablocks, cloth samples and costume'})
candidates=[]
# Intersect the actual armored torso from inside; broad yaw/pitch cover front,
# sides and rear. Entry and axis are then fixed in the native chest bone frame.
center=rig.matrix_world@rig.pose.bones['spine_03'].head
tree=BVHTree.FromPolygons(a['v'],a['t'],all_triangles=True)
for dz in (-.12,-.06,0,.06):
    for dx in (-.06,0,.06):
        origin=center+Vector((dx,0,dz))
        for yaw in range(0,360,20):
            for pitch in (-20,0,20,40,60):
                ya,pi=math.radians(yaw),math.radians(pitch)
                axis=Vector((math.cos(ya)*math.cos(pi),math.sin(ya)*math.cos(pi),math.sin(pi)))
                point,normal,idx,dist=tree.ray_cast(origin,axis,1)
                if point is None or dist>.35:continue
                # Shaft tip embedded 65mm; keep exposed endpoint outside armour.
                if normal.dot(axis)<.15:continue
                world=Matrix.Translation(point)@axis.to_track_quat('Z','Y').to_matrix().to_4x4()
                candidates.append({'basis':parent_inv@world,'dx':dx,'dz':dz,'yaw':yaw,'pitch':pitch,'entry':list(point),'axis':list(axis),'floor':0,'hits':0,'minimum_z':100})
assert candidates
frames=sorted(set(range(2,163,12))|{24,25,26,27,28,48,49,54,62,134,135,162})
parents={}
for f in frames:
    sc.frame_set(f);bpy.context.view_layer.update()
    parents[f]=arrow.matrix_world@arrow.matrix_basis.inverted()
    bank={n:surface(bpy.data.objects[n]) for n in names}
    for c in candidates:
        if c['floor'] or c['hits']:continue
        mw=parents[f]@c['basis']
        for v,t,n in local:
            q=shape([mw@p for p in v],t);c['minimum_z']=min(c['minimum_z'],q['lo'][2])
            c['floor']+=int(q['lo'][2]<.001)
            c['hits']+=sum(bool(hit(q,b)) for b in bank.values())
    print('COARSE_ARROW',f,'survivors',sum(not c['floor'] and not c['hits'] for c in candidates),flush=True)
ranked=[c for c in candidates if not c['floor'] and not c['hits']]
# Prefer front/side entry if clear, with a substantial exposed shaft.
ranked.sort(key=lambda c:(abs(c['pitch']-20),abs(c['dz']),abs(c['dx']),-c['minimum_z']))
record('coarse_search.json',{'source_sha256':SOURCE_SHA,'candidates':[{k:v for k,v in c.items() if k!='basis'} for c in candidates],'frames':frames,'survivors':len(ranked),'actual_arrow_local_meshes':[n for v,t,n in local]})
assert ranked,'No placement clears coarse gate; preserve revision before expanding search'
winner=None;trials=[]
for c in ranked[:40]:
    issues=[]
    for f in range(2,163):
        sc.frame_set(f);bpy.context.view_layer.update()
        if f not in parents:parents[f]=arrow.matrix_world@arrow.matrix_basis.inverted()
        bank={n:surface(bpy.data.objects[n]) for n in names}
        mw=parents[f]@c['basis']
        for v,t,n in local:
            q=shape([mw@p for p in v],t)
            if q['lo'][2]<.001:issues.append({'frame':f,'arrow':n,'floor_z':q['lo'][2]})
            for gear,b in bank.items():
                pairs=hit(q,b)
                if pairs:issues.append({'frame':f,'arrow':n,'gear':gear,'triangle_pairs':pairs})
        if f%20==0:print('FULL_ARROW',f,flush=True)
        if issues:break
    trials.append({'entry':c['entry'],'axis':c['axis'],'first_issues':issues})
    if not issues:winner=c;break
record('full_search.json',{'source_sha256':SOURCE_SHA,'trials':trials,'clear':winner is not None,'limits':'Actual integer-frame shaft and fletching vs sword/shield/arms/head/helmet/floor. Intended armored torso puncture excluded; cloth and entry neighbourhood require separate checks and visual review.'})
assert winner,'No finalist clears full gate; keep failed reports intact'
sc.frame_set(2);arrow.matrix_basis=winner['basis'];bpy.context.view_layer.update()
record('placement.json',{'basis':[list(row) for row in winner['basis']],'world_entry_frame2':winner['entry'],'world_axis_frame2':winner['axis'],'dx':winner['dx'],'dz':winner['dz'],'yaw':winner['yaw'],'pitch':winner['pitch'],'visibility_start':2,'original_arrow_geometry_unchanged':True})
sc.frame_start=0;sc.frame_end=162;sc.render.fps=30;sc.frame_set(0)
bpy.context.preferences.filepaths.save_version=0
dest=OUT/f'Varangian_Sword_Arrow_Clearance_{REV.upper()}.blend';assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=False)
record('manifest.json',{'source':str(SOURCE),'source_sha256':SOURCE_SHA,'candidate':dest.name,'candidate_sha256':sha(dest),'frames':[0,162],'fps':30,'method':'Approved R10 continuous cloak and R5 native weighted fall/release/passive shield unchanged; melee blood removed; original arrow fitted to actual torso entry with full native gear/floor search','state':'PROPOSED','author_review':'pending','game_installed':False,'garment':'Joined melee cloak | Native sewn panels','failed_arrow_source_sha256':OLD_SHA,'cloth_method':'R10 native solved samples unchanged'})
print('ARROW_SELECTED',winner['entry'],winner['axis'],flush=True)
