"""Reopened dressed action contact/support checks and complete fixed views."""
import importlib.util,json,math,sys
from pathlib import Path
import bpy
from mathutils import Matrix,Vector
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r40_native',HERE/'native.py');n=importlib.util.module_from_spec(sp);sp.loader.exec_module(n);a=n.a
def audit():
    sen=a.setup(True);sel=a.v.c.regions(sen);allowed=a.v.seam_permissions(sen);boot=a.boots(sen);records={};fit=json.loads((HERE/'fit_metrics.json').read_text())
    for kind in a.CLIPS:
        rows=[]
        for j in range(129):
            u=j/128;f=n.native(sen,kind,u);f['phase']=j+1;f['time_s']=u*a.DURATIONS[kind];sen.tt.rotation_euler.z=0;a.m.old.show(sen,f);p=f['pose']
            hits,contacts=a.a.totals(sen,sel,allowed);quiver={s:a.a.quiver_contacts(sen,sel,s) for s in 'lr'};grip=sen.H@f['bow'].translation
            props={name:sum(a.c.bs.crossings_away(obj,[o],[grip],.12) for o in sen.body+sen.review_shield+[sen.quiver]) for name,obj in [('bow',sen.bow),('string',sen.string)]}
            r={'phase':u,'body_hits':hits,'contacts':contacts,'quiver':quiver,'props':props,'sole':a.sole(sen,boot),'foot':{s:list(p.head('foot_'+s)) for s in 'lr'},'knee':{s:a.a.knee(p,s) for s in 'lr'},'left_elbow':a.a.left_signed(p),'right_elbow':a.a.signed_bend(p),'left_wrist':a.c.br.wrist_bend(p,'l',sen.grip['l']['straight']),'pelvis_z':p.head('pelvis').z,'bow_low_m':min((sen.bow.matrix_world@v.co).z for v in sen.bow.data.vertices)};rows.append(r)
            if j%16==0 or hits or sum(quiver.values()) or sum(props.values()):print('## native contacts',kind,j,hits,quiver,props,r['sole'],flush=True)
            a.write('native_progress.json',{'kind':kind,'rows':rows})
        drift={};stride=fit[kind]['stride_m']
        for side,(start,end) in fit[kind]['plants'].items():
            # Exclude easing, inspect every key and midpoint inside the plant.
            pts=[Vector(r['foot'][side])-Vector((0,stride*r['phase'],0)) for r in rows if start/64<=r['phase']<=end/64]
            assert len(pts)>10
            drift[side]=max((p.xy-q.xy).length for p in pts for q in pts)
        passed=all(r['body_hits']==0 and not sum(r['quiver'].values()) and not sum(r['props'].values()) and min(r['sole'].values())>=-.0002 and r['bow_low_m']>0 and 0<r['left_elbow']<90 and 0<r['right_elbow']<100 and r['left_wrist']<30.01 for r in rows)
        records[kind]={'rows':rows,'samples':129,'selected_sole_vertices':{str(k):len(v) for k,v in boot.items()},'plant_ankle_horizontal_drift_m':drift,'contacts_pass':passed,'stride_m':stride,'pelvis_bob_m':max(r['pelvis_z'] for r in rows)-min(r['pelvis_z'] for r in rows),'airborne_samples':sum(min(r['sole'].values())>.02 for r in rows)}
    a.write('audit.json',{'candidate_sha256':a.c.shot.sha(a.CANDIDATE),'actions':records,'limitations':'Every key and midpoint across both complete reopened loops: selected dressed arm surfaces, capped torso containment, both arms/quiver, bow/string against body/back shield/quiver with 12cm grip exclusion; nonempty weighted boot-bottom selection, ankle plant drift in authored moving-ground frame. Not continuous collision, physical balance, cloth simulation, all leg/skirt contacts or live game acceptance. Run includes deliberate flight. Root metre-to-tile calibration is not proved by native previews.'})
def clips():
    sen=a.setup(True);root=a.m.prior.prior.source;root.OUT=a.OUT
    first=n.native(sen,'walk',0);front=sen.H.to_3x3()@sen.chest_front(first['pose']);zero=-90-math.degrees(math.atan2(front.y,front.x))
    for kind in a.CLIPS:
        for j in range(32):
            f=n.native(sen,kind,j/32);f['phase']=j+1
            for label,angle in [('front',zero),('left',zero+90),('right',zero-90),('rear',zero+180),('quarter',45)]:root.render(sen,f,kind+'_'+label,angle)
            root.render(sen,f,kind+'_game',45,True)
            if j%8==0:print('## R40 rendered',kind,j,flush=True)
    a.write('review_inputs.json',{'candidate_sha256':a.c.shot.sha(a.CANDIDATE),'source_sha256':a.c.shot.sha(a.SOURCE),'donor_sha256':a.c.shot.sha(a.DONOR),'views':['front','left','right','rear','quarter','game'],'samples_per_view':32,'duration_s':a.DURATIONS,'production_materials':True,'installed':False,'author_review':'pending'})
if __name__=='__main__':{'audit':audit,'clips':clips}[sys.argv[sys.argv.index('--')+1]]()
