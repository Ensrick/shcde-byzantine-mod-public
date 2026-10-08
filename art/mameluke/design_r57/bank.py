"""Complete bow bank: 10 FPS equipped review plus critical native phases."""
from pathlib import Path
import sys,json,hashlib,math
sys.dont_write_bytecode=True
H=Path(__file__).resolve().parent;sys.path.insert(0,str(H))
import scene
import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
baseline=json.loads((H.parent/'design_r56/source_preservation.json').read_text())
frozen={r['path']:r['expected'] for r in baseline['checks']}
source_dir=Path('C:/Users/danjo/source/repos/shcde-byzantine-mod/art/border_rider/candidates/shared_mount')
for pattern in ('riding_*r8?.py','render_stationary_bank_r88.py'):
    for p in source_dir.glob(pattern):frozen[str(p)]=sha(p)
for p in (H.parent/'design_r56/SOURCE.json',):
    if p.exists():frozen[str(p)]=sha(p)
for p in (Path('D:/CodexArt/shcde-mameluke-design/design_r56/Saddle_Coverage_Underlap_R56.blend'),H.parent/'design_r56/coverage_audit.json'):
    frozen[str(p)]=sha(p)
assert all(sha(p)==h for p,h in frozen.items()),'Protected source changed before build'
x=scene.build();g=x['g'];m=x['m'];s=x['s'];OUT=scene.OUT
for module in list(sys.modules.values()):
    path=getattr(module,'__file__',None)
    if path and Path(path).parent==source_dir:frozen[path]=sha(path)

def equipment():
    targets=[m['by_name']['Mameluke_Seljuk_Eagle_Shield_R28'],m['by_name']['Mameluke_Arabic_Lance_R42']]
    moving=[s['flex'].obj,s['flex'].string]
    moving += [o for o in bpy.context.scene.objects if o.type=='MESH' and 'arrow' in o.name.lower() and not o.hide_render]
    trees={o:g['mesh_tree'](o) for o in targets+moving}
    return {ob.name+' / '+obj.name:len(trees[ob].overlap(trees[obj])) for ob in targets for obj in moving}

rows=[];images={};kinematic_failures=[];contacts=[];seams={};motions={};motion_meta={}
equipped_indices=set(range(0,121,3))|{25,55,62,70,119}
g['scene'].cycles.samples=8
for mode in ('stationary','riding'):
    for aim,(name,deg,edit,root) in enumerate(x['bank'].AIMS):
        first=None;previous=None;previous_index=None
        cached=[];horse_cached=[];bow_cached=[];arrow_cached=[]
        for i in sorted(equipped_indices):
            if i in equipped_indices:
                up,low,f,carry,bow,fitting=x['pose'](aim,i/30,mode)
                donor=edit.check(s,up,low,f,carry,bow,fitting)
                actual=equipment()
            else:
                up=edit.upper(s,i/30)
                low=m['stand'] if mode=='stationary' else x['forward'].lower(s,i/30,0)
                f,carry=edit.combine(s,up,low)
                p=f['pose']
                donor=dict(failures=[],limb_length_error_m=max(abs((p.head(b)-p.head(a)).length-p.length[a]) for a,b in [('upperarm_l','lowerarm_l'),('lowerarm_l','hand_l'),('upperarm_r','lowerarm_r'),('lowerarm_r','hand_r')]),lower_body_error=max(float(np.abs(np.array(p.m[n])-np.array(low['pose'].m[n])).max()) for n in p.order if n not in p.subtree('spine_01')),upper_transport_error=max(float(np.abs(np.array(p.m[n])-np.array(carry@up['pose'].m[n])).max()) for n in p.subtree('spine_01')))
                for key in ('limb_length_error_m','lower_body_error','upper_transport_error'):
                    if donor[key]>5e-6:donor['failures'].append(key)
                actual={}
            steps={n:x['bank'].c.short_delta(f['pose'].m[n].to_quaternion(),previous.m[n].to_quaternion()) for n in x['bank'].NAMES} if previous else {}
            if max(steps.values(),default=0)>22*(i-previous_index if previous_index is not None else 1):donor['failures'].append('sampled_average_continuity')
            row=dict(mode=mode,aim=name,index=i,time_s=i/30,equipped_geometry_checked=i in equipped_indices,donor=donor,step_deg=steps,actual_equipment_contacts=actual)
            rows.append(row)
            if donor['failures']:kinematic_failures.append(dict(mode=mode,aim=name,index=i,failures=donor['failures']))
            if any(actual.values()):contacts.append(dict(mode=mode,aim=name,index=i,pairs=actual))
            if i==0:first=f
            if i==120:
                seams[mode+'/'+name]=dict(pose_error=x['bank'].matrix_error(f['pose'].m,first['pose'].m),bow_matrix_error=float(np.max(np.abs(np.array(f['bow_m'])-np.array(first['bow_m'])))))
            previous=f['pose']
            previous_index=i
            if i<120 and i%3==0:
                basis=f['pose'].basis();bones=list(basis);horse_bones=list(f['horse_basis'])
                cached.append([np.array(basis[n]) for n in bones])
                horse_cached.append([np.array(f['horse_basis'][n]) for n in horse_bones])
                bow_cached.append(np.array(f['bow_m']))
                arrow_cached.append(np.array(f['arrow']) if f['arrow'] is not None else np.full((4,4),np.nan))
            if i<120 and i%3==0:
                path=OUT/'frames'/mode/name/f'{i:03d}.png'
                if not path.exists():g['shoot'](path,'game',384)
                images[str(path)]=sha(path)
            if i%30==0:print('## R57 bank',mode,name,i,'kinematic failures',len(kinematic_failures),'equipment contact samples',len(contacts),flush=True)
        (H/'bank_receipt.json').write_text(json.dumps(dict(checks=rows,frames=images,seams=seams,kinematic_failures=kinematic_failures,actual_equipment_contact_samples=contacts,underlap_live_error_m=x['underlap_errors'],source_hashes=frozen,native_fps=30,equipped_geometry_indices=sorted(equipped_indices),review_fps=10,review_resolution=384,duration_seconds=4,author_review='pending',installed=False),indent=2))
        key=mode+'_'+name
        motions[key+'_rider_basis']=np.asarray(cached,dtype=np.float32)
        motions[key+'_horse_basis']=np.asarray(horse_cached,dtype=np.float32)
        motions[key+'_bow_matrix']=np.asarray(bow_cached,dtype=np.float32)
        motions[key+'_arrow_matrix']=np.asarray(arrow_cached,dtype=np.float32)
        motion_meta[key]=dict(bones=bones,horse_bones=horse_bones,source=root,relative_aim_degrees=deg,fps=10,count=40,source_native_fps=30,source_frame_indices=list(range(0,120,3)))
        np.savez_compressed(OUT/'bow_motion_basis.npz',**motions)
        (OUT/'bow_motion_basis.json').write_text(json.dumps(motion_meta,indent=2))
        print('## R57 complete action',mode,name,flush=True)
assert all(sha(p)==h for p,h in frozen.items()),'Protected source changed during bank'
x['pose'](0,0,'riding')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'Mameluke_R57_Live_Review_Setup.blend'))
print('## R57 bank finished',len(rows),'checks',len(images),'renders; actual equipment contact samples',len(contacts),flush=True)
# Numeric flags never manufacture author acceptance. Keep evidence even when
# a visually useful candidate exposes an actual equipment problem.
assert not kinematic_failures,'Kinematic regressions; inspect bank_receipt.json'
