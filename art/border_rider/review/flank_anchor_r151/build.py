"""Rebuild new rigid equipment only from protected R147 actor scenes."""
import sys,json,math
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136'),str(R/'art/border_rider/review/right_shoulder_carry_r150')]
import probe,inspect_fitting as read,geometry_reader as geo,propagate as preserve,rigid_lance,body_frame,build_sling as shapes
def mesh(name,points,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.materials.append(mat);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob

def keyed(ob,states,clock):
    ob.matrix_world=Matrix.Identity(4);ob.data.vertices.foreach_set('co',np.asarray(states[0],np.float32).ravel())
    for i,points in enumerate(states):
        k=ob.shape_key_add(name='R151_Flank_Carry_'+str(i));k.data.foreach_set('co',np.asarray(points,np.float32).ravel());k.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
        assert abs(k.frame-i*10)<.006
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='source_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='source_clock*2';ob.data.update()

def axis_at(path,phase):
    q=(phase-691)/5;i=min(23,int(q));t=q-i;a=(1-t)*np.array(path[i]['axis'])+t*np.array(path[i+1]['axis']);return a/np.linalg.norm(a)

def clear_axis(bottom,wanted,rot,off,parts,tree):
    local=np.load(P/'_work/canonical_lance.npz');tilt=math.degrees(math.acos(np.clip(wanted[2],-1,1)));az=math.degrees(math.atan2(wanted[1],wanted[0]));deltas=sorted([(t,a) for t in (-3,-2,-1,-.5,0,.5,1,2,3) for a in (-6,-4,-2,-1,0,1,2,4,6)],key=lambda q:q[0]**2+q[1]**2*.3)
    for dt,da in deltas:
        t=math.radians(tilt+dt);a=math.radians(az+da);axis=np.array([math.sin(t)*math.cos(a),math.sin(t)*math.sin(a),math.cos(t)]);points=__import__('carry_motion').lance_points(local['points'],axis,bottom)
        if probe.collisions(points,local['triangles'],parts):continue
        seat=bottom+axis*((1.98-bottom[2])/axis[2]);p,n,i,d=tree.find_nearest(Vector(seat));lp=rot.T@(np.array(p)-off)
        if d>.09 or lp[1]<-.14 or not 1.78<lp[2]<2.15:continue
        return axis,(dt,da)
    return None,None

def main():
    dest=O/'fitting_manifest.json';assert not dest.exists();rows=json.loads((O/'chosen.json').read_bytes())['records'];library_record=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());library=R/library_record['canonical_library'];assert read.sha(library)==library_record['canonical_library_sha256'];local=np.load(P/'_work/canonical_lance.npz')['points'];ref=np.load(P/'_work/body_reference.npz')['points'];results=[]
    for row in rows:
        src=R/row['source'];assert read.sha(src)==row['source_sha256'];bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691);tref=np.load(O/('_work/'+row['id']+'_tack.npz'))['points'];clock=bpy.data.objects['BR_R89_Chest_Clasp'].data.shape_keys;originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};actions=preserve.actions();mat=read.obj('BR_Spear_Strap').data.materials[0];guides=[];rings=[];tabs=[];motion=[]
        for a in bpy.data.actions:a.use_fake_user=True
        for j in range(241):
            f=691+j/2;rot,off,tr,to,_,yaw=probe.measured(row,ref,tref,f);bottom=tr@np.array(row['lower_reference'])+to;phase=691+clock.eval_time/10;wanted=axis_at(row['path'],phase);cp,ct=geo.world(bpy.data.objects['BR_R89_Loop_Fitted_Cloth']);tree=BVHTree.FromPolygons(cp,ct,all_triangles=True);parts=[]
            for ob in sc.objects:
                if ob.type=='MESH' and not ob.hide_render and ob.visible_camera:
                    p,t=geo.world(ob)
                    if len(t):parts.append((ob.name,p.min(0),p.max(0),BVHTree.FromPolygons(p,t,all_triangles=True)))
            axis,delta=clear_axis(bottom,wanted,rot,off,parts,tree)
            if axis is None:
                (O/'fine_failure.json').write_text(json.dumps({'id':row['id'],'frame':f,'phase':phase,'bottom':bottom.tolist(),'wanted':wanted.tolist()})+'\n');raise RuntimeError('No bounded half-phase carry fit')
            guides.append(np.array([bottom,bottom+axis]));seat=bottom+axis*((1.98-bottom[2])/axis[2]);surface,normal,idx,distance=tree.find_nearest(Vector(seat));surface=np.array(surface);p,rf=shapes.ring(seat,axis);rings.append(p);p,tf=shapes.strip([surface, (surface+seat)/2,seat-axis*.008],width=.025,thickness=.004);tabs.append(p);motion.append({'frame':f,'phase':phase,'bottom':bottom.tolist(),'axis':axis.tolist(),'seat':seat.tolist(),'surface':surface.tolist(),'surface_distance':distance,'yaw':yaw,'fine_delta_deg':delta})
            if j%60==0:print('## R151 HALF FIT',row['id'],f,flush=True)
        with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
        pole=b.objects[0];sc.collection.objects.link(pole);pole.name='R151_Flank_Anchored_Lance';pole.hide_render=False;pole.visible_camera=True;guide=mesh('R151_Flank_Lance_Guide',guides[0],[],mat);keyed(guide,guides,clock);guide.hide_render=True;guide.visible_camera=False;rigid_lance.attach(pole,guide,local);band=mesh('R151_Sliding_Upper_Loop',rings[0],rf,mat);keyed(band,rings,clock);tab=mesh('R151_Short_Shoulder_Tab',tabs[0],tf,mat);keyed(tab,tabs,clock)
        for n,d in originals.items():assert preserve.mesh_digest(bpy.data.objects[n])==d,n
        now=preserve.actions();assert all(now.get(n)==d for n,d in actions.items());sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;sc.render.fps_base=1;read.frame(691);bpy.context.preferences.filepaths.save_version=0;path=O/'_work'/('Border_Rider_'+row['id']+'_Flank_R151A.blend');assert not path.exists();bpy.ops.wm.save_as_mainfile(filepath=str(path),compress=True)
        results.append({**row,'candidate':path.relative_to(R).as_posix(),'candidate_sha256':read.sha(path),'guide':guide.name,'new_parts':[pole.name,band.name,tab.name],'motion':motion,'original_mesh_fingerprints':originals,'original_action_fingerprints':actions,'lance_length_m':2.76,'installed':False});print('## R151 BUILT',row['id'],flush=True)
    dest.write_text(json.dumps({'schema':'r151-right-flank-source/1','sources':results,'installed':False,'author_review':'pending'},indent=2)+'\n',encoding='utf-8')
if __name__=='__main__':main()
