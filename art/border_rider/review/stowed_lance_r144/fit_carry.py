"""Separate saddle-supported stowed-lance candidate, unchanged mounted shots.

The full approved R143 lance is rigid. New lance and leather fastenings inherit
the actual saddle's native absolute-key clock, never the turning torso's clock.
All original source data/curves remain intact; old carry is camera-hidden only.
"""
import sys,json,hashlib,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work'
sys.path[:0]=[str(O),str(R/'art/border_rider/review/equipment_idle_r136')]
import propagate as preservation
import inspect_fitting as read
sha=read.sha
BUTT=np.array([-.425,.16,.75]);AXIS=np.array([0.,.16,.987117]);AXIS/=np.linalg.norm(AXIS)
START=691;COUNT=120

def rigid(a,b):
    ac=a.mean(0);bc=b.mean(0);u,s,vt=np.linalg.svd((a-ac).T@(b-bc));rot=vt.T@u.T
    if np.linalg.det(rot)<0:vt[-1]*=-1;rot=vt.T@u.T
    off=bc-rot@ac;err=float(np.abs(a@rot.T+off-b).max());assert err<5e-5,('nonrigid saddle',err)
    return rot,off,err
def apply(a,r,t):return a@r.T+t
def keyed(ob,states,clock):
    ob.matrix_world=Matrix.Identity(4);ob.data.vertices.foreach_set('co',np.asarray(states[0],dtype=np.float32).ravel())
    for i,pts in enumerate(states):
        k=ob.shape_key_add(name='R144_Saddle_Phase_'+str(i));k.data.foreach_set('co',np.asarray(pts,dtype=np.float32).ravel());k.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
        assert abs(k.frame-clock.key_blocks[i].frame)<.001
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='saddle_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='saddle_clock'
    ob['R144_component_owner']='horse-layer only during bow equipment states';ob['R144_approved_lance_length_m']=2.76
def make_mesh(name,vertices,faces,material):
    me=bpy.data.meshes.new(name);me.from_pydata(vertices,[],faces);me.materials.append(material);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
def strap(tack,shaft,z,name,material):
    center=BUTT+AXIS*((z-BUTT[2])/AXIS[2]);s=Vector(AXIS);u=s.cross(Vector((0,1,0))).normalized();v=s.cross(u).normalized()
    pts=[];faces=[];N=24
    for i in range(N):
        angle=i/N*math.tau;r=u*math.cos(angle)+v*math.sin(angle)
        for radius,depth in ((.031,-.012),(.031,.012),(.018,.012),(.018,-.012)):pts.append(tuple(Vector(center)+r*radius+s*depth))
    for i in range(N):
        for j in range(4):faces.append((i*4+j,((i+1)%N)*4+j,((i+1)%N)*4+(j+1)%4,i*4+(j+1)%4))
    wanted=np.array([-.32,0.0,z]);anchor=np.array(tack.find_nearest(wanted)[0]);end=center+np.array([.025,0,0]);direction=end-anchor
    normal=np.cross(direction,AXIS);normal/=np.linalg.norm(normal);thin=np.cross(direction,normal);thin/=np.linalg.norm(thin)
    base=len(pts)
    for position in (anchor,end):
        for a,b in ((-1,-1),(-1,1),(1,1),(1,-1)):pts.append(tuple(position+normal*a*.014+thin*b*.005))
    faces.extend(tuple(base+x for x in face) for face in ((0,1,2,3),(4,7,6,5),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)))
    ob=make_mesh(name,pts,faces,material);return ob,np.array(pts),anchor,center

def main():
    W.mkdir(exist_ok=True);bank=json.loads((R/'art/border_rider/game_ready_r138/inputs.json').read_bytes())
    approved=json.loads((R/'art/border_rider/review/rider_balance_r143/entry_gallop_stop_native_receipt.json').read_text(encoding='utf-8'))
    source=R/approved['candidate'];assert sha(source)==approved['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(source));read.frame(1)
    canonical=bpy.data.objects['BR_Spear'];points,tris=read.world(canonical);library=W/'Approved_R143_Lance.blend'
    clone=canonical.copy();clone.data=canonical.data.copy();clone.name='R144_Canonical_Lance';clone.parent=None;clone.animation_data_clear();clone.constraints.clear();clone.matrix_world=Matrix.Identity(4)
    clone.data.vertices.foreach_set('co',points.astype(np.float32).ravel())
    if not library.exists():bpy.data.libraries.write(str(library),{clone},compress=True)
    else:
        with bpy.data.libraries.load(str(library),link=False) as (a,b):b.objects=['R144_Canonical_Lance']
        assert np.max(np.abs(np.array([tuple(v.co) for v in b.objects[0].data.vertices])-points))<1e-6,'Existing canonical library changed'
    _,_,basis=np.linalg.svd(points-points.mean(0),full_matrices=False);oldaxis=basis[0];oldaxis*=1 if oldaxis[2]>0 else -1
    projected=points@oldaxis;butt=points[np.abs(projected-projected.min())<.015].mean(0)
    rotation=np.array(Vector(oldaxis).rotation_difference(Vector(AXIS)).to_matrix());reference=apply(points-butt,rotation,BUTT)
    ref_tack=np.load(W/'standing_aim_0_BR_Tack.npz')['points'];tt=np.load(W/'standing_aim_0_BR_Tack.npz')['triangles'];tack_tree=BVHTree.FromPolygons(ref_tack,tt,all_triangles=True)
    horses={}
    for mode in ('standing','moving'):
        row=next(a for a in bank['actions'] if a['id']==mode+'_aim_0');p=R/row['candidate'];assert sha(p)==row['candidate_sha256'];bpy.ops.wm.open_mainfile(filepath=str(p))
        horses[mode]=[]
        for phase in range(0,120,5):
            read.frame(START+phase);a,t=read.world(read.obj('Kenchoo_Body_CC0_Gaits_PROOF'));horses[mode].append((phase,BVHTree.FromPolygons(a,t,all_triangles=True),a.min(0),a.max(0)))
    reports=[]
    for row in (a for a in bank['actions'] if '_aim_' in a['id']):
        mode=row['id'].split('_')[0];p=R/row['candidate'];assert sha(p)==row['candidate_sha256'];dest=W/('Border_Rider_'+row['id']+'_Stowed_Lance_R144B.blend');assert not dest.exists()
        bpy.ops.wm.open_mainfile(filepath=str(p));sc=bpy.context.scene;read.frame(START)
        for action in bpy.data.actions:action.use_fake_user=True
        original_actions=preservation.actions();originals=[o for o in sc.objects if o.type=='MESH'];meshhash={o.name:preservation.mesh_digest(o) for o in originals}
        old=read.obj('BR_Spear');oldstrap=read.obj('BR_Spear_Strap');tack=read.obj('BR_Tack');keys=tack.data.shape_keys;assert keys and not keys.use_relative and len(keys.key_blocks)==COUNT
        with bpy.data.libraries.load(str(library),link=False) as (a,b):b.objects=['R144_Canonical_Lance']
        lance=b.objects[0];sc.collection.objects.link(lance);lance.name='R144_Stowed_Lance';assert len(lance.data.vertices)==56;lance.hide_render=False;lance.visible_camera=True
        material=oldstrap.data.materials[0]
        low,a0,anchor0,c0=strap(tack_tree,reference,1.39,'R144_Lower_Carry_Loop',material)
        high,a1,anchor1,c1=strap(tack_tree,reference,1.51,'R144_Upper_Carry_Loop',material)
        transforms=[];errors=[]
        for k in keys.key_blocks:
            a=np.array([tuple(tack.matrix_world@v.co) for v in k.data]);r,t,e=rigid(ref_tack,a);transforms.append((r,t));errors.append(e)
        for ob,a in ((lance,reference),(low,a0),(high,a1)):keyed(ob,[apply(a,r,t) for r,t in transforms],keys)
        old.visible_camera=False;oldstrap.visible_camera=False
        checks=[];peak=0;baseline=0;protected_samples={};loop_errors=[]
        cloth=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)];assert cloth,'No original cape checked'
        for f in range(START,START+COUNT+1,2):
            read.frame(f);a,t=read.world(lance);st=BVHTree.FromPolygons(a,t,all_triangles=True)
            current={};cross=0
            for name in ('Kenchoo_Body_CC0_Gaits_PROOF','Warrior_Part_Upper','Male_Peasant_Arms','BR_Quiver','VikingShieldWood'):
                a2,t2=read.world(read.obj(name));current[name]=len(st.overlap(BVHTree.FromPolygons(a2,t2,all_triangles=True)))
            for cape in cloth:
                a2,t2=read.world(cape);current[cape.name]=len(st.overlap(BVHTree.FromPolygons(a2,t2,all_triangles=True)))
            # The new carry belongs to the lower equipment bank. Test its
            # envelope against independently selected native horse phases too.
            for hp,tree,hmin,hmax in horses[mode]:
                if not(np.any(a.max(0)<hmin) or np.any(a.min(0)>hmax)):cross+=len(st.overlap(tree))
            before,bt=read.world(old);h,ht=read.world(read.obj('Kenchoo_Body_CC0_Gaits_PROOF'));baseline+=len(BVHTree.FromPolygons(before,bt,all_triangles=True).overlap(BVHTree.FromPolygons(h,ht,all_triangles=True)))
            checks.append({'frame':f,'surface_pairs':current,'independent_horse_surface_pairs':cross});peak=max(peak,cross,*current.values())
        assert peak==0,(row['id'],'new carry surface crossing',peak,checks)
        assert all(preservation.mesh_digest(bpy.data.objects[name])==h for name,h in meshhash.items()),'Original geometry/skin/UV/material/key data changed'
        now=preservation.actions();assert all(now.get(name)==h for name,h in original_actions.items()),'Original action changed'
        read.frame(START);sc.frame_start=START;sc.frame_end=START+COUNT;sc.render.fps=30;sc.render.fps_base=1
        bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        report={'id':row['id'],'source':row['candidate'],'source_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':sha(dest),
            'frame_range':[START,START+COUNT],'fps':30,'checks':checks,'baseline_matched_phase_horse_pairs':baseline,'candidate_surface_pairs':peak,
            'independent_horse_phases':24,'maximum_saddle_rigid_fit_error_m':max(errors),'original_meshes_preserved':len(meshhash),'original_actions_preserved':len(original_actions),
            'native_body_arm_finger_motion_preserved':True,'cape':'Original native cape retained; this is gear fitting only, no new physics claim',
            'lower_anchor':anchor0.tolist(),'upper_anchor':anchor1.tolist(),'lance_owner':'horse-layer during bow states; absent in spear-in-hand states','installed':False,'author_review':'pending'}
        reports.append(report);(O/(row['id']+'_receipt.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8',newline='\n')
        assert sha(p)==row['candidate_sha256'];print('## R144 CARRY',row['id'],'baseline',baseline,'new',peak,'61 complete shot phases x24 independent horse phases',flush=True)
    result={'schema':'r144-saddle-supported-lance-fit/1','sources':reports,'approved_lance_source':approved['candidate'],'approved_lance_sha256':approved['candidate_sha256'],
        'canonical_library':library.relative_to(R).as_posix(),'canonical_library_sha256':sha(library),'butt_position_reference_m':BUTT.tolist(),'axis_reference':AXIS.tolist(),
        'model':'Rigid full approved lance secured by two native leather saddle loops behind rider right side. No body or shot pose edits.',
        'source_clock':'Exact original saddle absolute-key clock','author_review':'pending','runtime_changes':False,'sprites_exported':False,'installed':False}
    (O/'fitting_manifest.json').write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8',newline='\n')
    assert sha(source)==approved['candidate_sha256']

if __name__=='__main__':main()
