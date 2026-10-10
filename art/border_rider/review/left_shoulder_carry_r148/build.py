"""Separate, reversible left-shoulder carry, preserving R147 bow-only sources."""
import sys,json,math,os
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
from mathutils.bvhtree import BVHTree
O=Path(__file__).resolve().parent;R=O.parents[3];W=O/'_work';P=R/'art/border_rider/review/shoulder_sling_r146'
sys.path[:0]=[str(O),str(P),str(R/'art/border_rider/review/stowed_lance_r144'),str(R/'art/border_rider/review/equipment_idle_r136')]
import probe,body_frame,rigid_lance,inspect_fitting as read,geometry_reader as geo,propagate as preserve
import build_sling as shapes
IDS=('standing_aim_0','standing_aim_4','moving_aim_0','moving_aim_4')

def mesh(name,points,faces,mat):
    me=bpy.data.meshes.new(name);me.from_pydata(points,[],faces);me.materials.append(mat);ob=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(ob);return ob
def keyed(ob,states,clock):
    ob.matrix_world=Matrix.Identity(4);ob.data.vertices.foreach_set('co',np.asarray(states[0],np.float32).ravel())
    for i,pts in enumerate(states[:-1]):
        key=ob.shape_key_add(name='R148_Phase_'+str(i));key.data.foreach_set('co',np.asarray(pts,np.float32).ravel());key.interpolation='KEY_LINEAR'
        if i==0:ob.data.shape_keys.use_relative=False
        assert abs(key.frame-clock.key_blocks[i].frame)<.001
    d=ob.data.shape_keys.driver_add('eval_time');d.driver.type='SCRIPTED';v=d.driver.variables.new();v.name='torso_clock';v.type='SINGLE_PROP';v.targets[0].id_type='KEY';v.targets[0].id=clock;v.targets[0].data_path='eval_time';d.driver.expression='torso_clock';ob.data.update()

def main():
    bank=json.loads((R/'art/border_rider/review/bow_invisible_r147/inputs.json').read_bytes());prior=json.loads((R/'art/border_rider/review/stowed_lance_r144/fitting_manifest.json').read_bytes());option=json.loads((O/'chosen.json').read_bytes());ref=np.load(P/'_work/body_reference.npz')['points'];local=np.load(P/'_work/canonical_lance.npz')['points'];library=R/prior['canonical_library'];assert read.sha(library)==prior['canonical_library_sha256'];records=[];trial=os.environ.get('R148_TRIAL','R148A')
    fitted=json.loads((O/'smooth_motion.json').read_bytes()) if trial!='R148A' and os.environ.get('R148_FIXED')!='1' else None
    for ident in IDS:
        row=next(r for r in bank['actions'] if r['id']==ident);src=R/row['candidate'];assert read.sha(src)==row['candidate_sha256'];dest=W/('Border_Rider_'+ident+'_Left_Shoulder_'+trial+'.blend');assert not dest.exists();bpy.ops.wm.open_mainfile(filepath=str(src));sc=bpy.context.scene;read.frame(691)
        for a in bpy.data.actions:a.use_fake_user=True
        originals={o.name:preserve.mesh_digest(o) for o in sc.objects if o.type=='MESH'};actions=preserve.actions();clasp=bpy.data.objects['BR_R89_Chest_Clasp'];clock=clasp.data.shape_keys;assert len(clock.key_blocks)==120;poses=[]
        for f in range(691,812):
            read.frame(f);pts,_=geo.world(clasp);rot,off,err=body_frame.fit(ref,pts);assert err<.00001;poses.append({'frame':f,'rotation':rot.tolist(),'translation':off.tolist(),'fit_error':err})
        support,axes,bottom=probe.trajectory(poses,option)
        if fitted:
            fit=next(r for r in fitted['sources'] if r['id']==ident);assert not fit['failures'];assert fit['source_sha256']==row['candidate_sha256'];support=np.array(fit['supports']);axes=np.array(fit['axes']);bottom=np.array(fit['bottoms'])
        with bpy.data.libraries.load(str(library),link=False) as(a,b):b.objects=['R144_Canonical_Lance']
        lance=b.objects[0];sc.collection.objects.link(lance);lance.name='R148_Left_Shoulder_Lance';lance.hide_render=False;lance.visible_camera=True;mat=read.obj('BR_Spear_Strap').data.materials[0]
        guide=mesh('R148_Rigid_Carry_Guide',[bottom[0],bottom[0]+axes[0]],[],mat);keyed(guide,[np.array([b,b+a]) for b,a in zip(bottom,axes)],clock);guide.hide_render=True;guide.visible_camera=False;rigid_lance.attach(lance,guide,local)
        # Small shoulder support wraps close to the garment. Avoid the rejected
        # long horizontal sling connectors. Mount geometry alone is added.
        collar=[];ribbon=[];collar_faces=ribbon_faces=None;mount_gaps=[]
        cloth=[o for o in sc.objects if o.type=='MESH' and not o.hide_render and o.visible_camera and ('Cloth' in o.name or 'Mantle' in o.name)]
        assert cloth
        for i,f in enumerate(range(691,812)):
            read.frame(f);rot=np.array(poses[i]['rotation']);off=np.array(poses[i]['translation']);point=support[i];axis=axes[i];pts,collar_faces=shapes.ring(point,axis);collar.append(pts)
            seed=rot@np.array([.24,-.015,2.06])+off;trees=[BVHTree.FromPolygons(*geo.world(o),all_triangles=True) for o in cloth];hits=[t.find_nearest(Vector(seed)) for t in trees];hits=[h for h in hits if h[0] is not None];hit=min(hits,key=lambda h:h[3]);anchor=np.array(hit[0])+rot@np.array([.0,.012,.0]);end=point-rot@np.array([.019,0,0]);middle=(anchor+end)/2+rot@np.array([0,.018,.012]);path=[anchor,middle,end];pts,ribbon_faces=shapes.strip(path,width=.028,thickness=.005);ribbon.append(pts);mount_gaps.append(float(np.linalg.norm(end-anchor)))
        band=mesh('R148_Shoulder_Leather_Collar',collar[0],collar_faces,mat);keyed(band,collar,clock);tab=mesh('R148_Shoulder_Leather_Tab',ribbon[0],ribbon_faces,mat);keyed(tab,ribbon,clock)
        for n,h in originals.items():assert preserve.mesh_digest(bpy.data.objects[n])==h,('Original mesh changed',n)
        now=preserve.actions();assert all(now.get(n)==h for n,h in actions.items())
        sc.frame_start=691;sc.frame_end=811;sc.render.fps=30;sc.render.fps_base=1;read.frame(691);bpy.context.preferences.filepaths.save_version=0;bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        record={'id':ident,'source':row['candidate'],'source_sha256':row['candidate_sha256'],'candidate':dest.relative_to(R).as_posix(),'candidate_sha256':read.sha(dest),'option':option,'original_mesh_fingerprints':originals,'original_action_fingerprints':actions,'new_parts':[lance.name,band.name,tab.name],'guide':guide.name,'frame_range':[691,811],'fps':30,'source_clasp_residual_m':max(p['fit_error'] for p in poses),'max_connector_length_m':max(mount_gaps),'lance_length_m':2.76,'physics':'No free rigid-body simulation. Measured torso socket with bounded angular carry and explicit geometry collision audit.','source_approval':'pending','installed':False};records.append(record)
        (O/(ident+'_receipt.json')).write_text(json.dumps(record,indent=2)+'\n',encoding='utf-8',newline='\n');assert read.sha(src)==row['candidate_sha256'];print('## R148 BUILT',ident,'connector',round(max(mount_gaps),3),flush=True)
    (O/'fitting_manifest.json').write_text(json.dumps({'schema':'r148-left-shoulder-carry/1','sources':records,'author_review':'pending','installed':False,'sprites_exported':False},indent=2)+'\n',encoding='utf-8',newline='\n')
if __name__=='__main__':main()
