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
if int(REV[1:])>=5:
    local=[([Vector((p.x,p.y,min(.26,p.z))) for p in v] if n.endswith('shaft') else v,t,n) for v,t,n in local]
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
for n in blood:
    obj=bpy.data.objects[n]
    if obj.animation_data and obj.animation_data.action:obj.animation_data.action.use_fake_user=True
    bpy.data.objects.remove(obj,do_unlink=True)
# Recreate exact old arrow mesh/material datablocks using linked-library append.
with bpy.data.libraries.load(str(OLD),link=False) as (a,b):b.objects=['Overnight arrow shaft','Overnight arrow fletching']
arrow,wing=b.objects
for obj in (arrow,wing):sc.collection.objects.link(obj)
if int(REV[1:])>=5:
    for v in arrow.data.vertices:v.co.z=min(.26,v.co.z)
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
failed_round=OUT.parent/'r2'
if REV not in ('r1','r2'):
    if int(REV[1:])>=4:failed_round=OUT.parent/'r3'
    prior=json.loads((failed_round/'coarse_search.json').read_text());assert prior['source_sha256']==SOURCE_SHA
    candidates=[]
    for c0 in prior['candidates']:
        if c0['floor'] or c0['hits']:continue
        c=dict(c0);world=Matrix.Translation(Vector(c['entry']))@Vector(c['axis']).to_track_quat('Z','Y').to_matrix().to_4x4()
        c.update(basis=parent_inv@world,floor=0,hits=0,minimum_z=100,cloth_hits=0);candidates.append(c)
    failures=json.loads((OUT.parent/'r2/contact_checks.json').read_text());assert failures['candidate_sha256']=='80bb52fac3700ab8e2c3cfaf2c18744cdd57e80a463872ea69b19a0e9cb6d255'
    failure_frames={x['frame'] for x in failures['exterior_cloth_contacts']}
    if int(REV[1:])>=4:
        bg=json.loads((OUT.parent/'r3/bg_contact_checks.json').read_text());assert bg['candidate_sha256']=='e4616282895bfdebc12e0d5480d5076a3a69004a673a7b5102cf54b065295ab0'
        failure_frames|={x['frame']+d for x in bg['issues'] for d in (-.5,0,.5)}
    if int(REV[1:])>=5:
        r4=json.loads((OUT.parent/'r4/full_search.json').read_text());assert r4['source_sha256']==SOURCE_SHA and not r4['clear'] and len(r4['trials'])==1
        c0=r4['trials'][0];assert c0['first_issues'][0]['frame']==45 and 'floor_z' in c0['first_issues'][0]
        world=Matrix.Translation(Vector(c0['entry']))@Vector(c0['axis']).to_track_quat('Z','Y').to_matrix().to_4x4()
        candidates=[dict(basis=parent_inv@world,entry=c0['entry'],axis=c0['axis'],dx=0,dz=0,yaw=280,pitch=-20,floor=0,hits=0,minimum_z=100)]
        failure_frames|={44.5,45,45.5,46,46.5,47}
else:failure_frames=set()
frames=sorted(set(range(2,163,12))|{24,25,26,27,28,48,49,54,62,134,135,162}|failure_frames)
if int(REV[1:])>=4:frames=[2,48,49,50,51,47.5,48.5,49.5,50.5,51.5,54,90,162]
def set_frame(f):sc.frame_set(int(f),subframe=f%1);bpy.context.view_layer.update()
def exterior(v):
    return [Vector((p.x,p.y,max(p.z,.05))) for p in v]
costume_names=['Joined melee cloak | Native sewn panels','Varangian_Armour_Torso','Varangian_Armour_BG','Varangian_Armour_Throat','Chest clasp disk','Chest clasp inset','Chest clasp boss']
def cloth_contacts(mw,costume):
    result=0
    for v,t,n in local:
        q=shape([mw@p for p in (exterior(v) if n.endswith('shaft') else v)],t)
        result+=sum(bool(hit(q,b)) for b in costume.values())
    return result
parents={}
for f in frames:
    set_frame(f)
    parents[f]=arrow.matrix_world@arrow.matrix_basis.inverted()
    bank={n:surface(bpy.data.objects[n]) for n in names}
    cloth={n:surface(bpy.data.objects[n]) for n in costume_names}
    for c in candidates:
        if c['floor'] or c['hits']:continue
        mw=parents[f]@c['basis']
        for v,t,n in local:
            q=shape([mw@p for p in v],t);c['minimum_z']=min(c['minimum_z'],q['lo'][2])
            c['floor']+=int(q['lo'][2]<.001)
            c['hits']+=sum(bool(hit(q,b)) for b in bank.values())
        c['hits']+=cloth_contacts(mw,cloth)
    print('COARSE_ARROW',f,'survivors',sum(not c['floor'] and not c['hits'] for c in candidates),flush=True)
ranked=[c for c in candidates if not c['floor'] and not c['hits']]
# Prefer front/side entry if clear, with a substantial exposed shaft.
ranked.sort(key=lambda c:(abs(c['pitch']-20),abs(c['dz']),abs(c['dx']),-c['minimum_z']))
record('coarse_search.json',{'source_sha256':SOURCE_SHA,'candidates':[{k:v for k,v in c.items() if k!='basis'} for c in candidates],'frames':frames,'survivors':len(ranked),'actual_arrow_local_meshes':[n for v,t,n in local]})
assert ranked,'No placement clears coarse gate; preserve revision before expanding search'
winner=None;trials=[]
for c in ranked[:40]:
    issues=[]
    for f in sorted(set(range(2,163))|failure_frames):
        set_frame(f)
        if f not in parents:parents[f]=arrow.matrix_world@arrow.matrix_basis.inverted()
        bank={n:surface(bpy.data.objects[n]) for n in names}
        cloth={n:surface(bpy.data.objects[n]) for n in costume_names}
        mw=parents[f]@c['basis']
        for v,t,n in local:
            q=shape([mw@p for p in v],t)
            if q['lo'][2]<.001:issues.append({'frame':f,'arrow':n,'floor_z':q['lo'][2]})
            for gear,b in bank.items():
                pairs=hit(q,b)
                if pairs:issues.append({'frame':f,'arrow':n,'gear':gear,'triangle_pairs':pairs})
        if cloth_contacts(mw,cloth):issues.append({'frame':f,'arrow':'exposed shaft/fletching','body':'rendered cloak'})
        if f%20==0:print('FULL_ARROW',f,flush=True)
        if issues:break
    trials.append({'entry':c['entry'],'axis':c['axis'],'first_issues':issues})
    if not issues:winner=c;break
record('full_search.json',{'source_sha256':SOURCE_SHA,'trials':trials,'clear':winner is not None,'frames':sorted(set(range(2,163))|failure_frames),'limits':'Actual shaft and fletching vs sword/shield/arms/head/helmet/floor, plus arrow exterior beyond50mm puncture neighbourhood vs rendered cloak, at every visible integer frame and preserved R2 failure half frames. Saved-scene additional half frames and torso entry check remain separate.'})
assert winner,'No finalist clears full gate; keep failed reports intact'
sc.frame_set(2);arrow.matrix_basis=winner['basis'];bpy.context.view_layer.update()
record('placement.json',{'basis':[list(row) for row in winner['basis']],'world_entry_frame2':winner['entry'],'world_axis_frame2':winner['axis'],'dx':winner['dx'],'dz':winner['dz'],'yaw':winner['yaw'],'pitch':winner['pitch'],'visibility_start':2,'original_arrow_geometry_unchanged':int(REV[1:])<5,'shaft_tail_max_z':.26 if int(REV[1:])>=5 else .275,'shaft_nock_trim_m':.015 if int(REV[1:])>=5 else 0,'original_fletching_unchanged':True})
sc.frame_start=0;sc.frame_end=162;sc.render.fps=30;sc.frame_set(0)
bpy.context.preferences.filepaths.save_version=0
dest=OUT/f'Varangian_Sword_Arrow_Clearance_{REV.upper()}.blend';assert not dest.exists()
bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=False)
record('manifest.json',{'source':str(SOURCE),'source_sha256':SOURCE_SHA,'candidate':dest.name,'candidate_sha256':sha(dest),'frames':[0,162],'fps':30,'method':'Approved R10 continuous cloak and R5 native weighted fall/release/passive shield unchanged; melee blood removed; original arrow fitted to actual torso entry with full native gear/floor search','state':'PROPOSED','author_review':'pending','game_installed':False,'garment':'Joined melee cloak | Native sewn panels','failed_arrow_source_sha256':OLD_SHA,'cloth_method':'R10 native solved samples unchanged'})
print('ARROW_SELECTED',winner['entry'],winner['axis'],flush=True)
