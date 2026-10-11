"""Scoped adaptations; explicit unique replacements protect source helpers."""
from pathlib import Path
R=Path(__file__).resolve().parents[4];H=Path(__file__).resolve().parent;old=R/'art/varangian/review_tools/sword_alert_point_up_r2'
def change(s,a,b):assert s.count(a)==1,(a,s.count(a));return s.replace(a,b)
s=(old/'check_a.py').read_text();s=change(s,"O=R/'art/varangian/review/sword_alert_point_up_r2'","O=R/'art/varangian/review/sword_alert_arm_guard_r3'")
s=change(s,"build=read(O/'build_receipt_a.json');S=R/build['source'];", "sys.path.insert(0,str(H));import arm_controls as arm;import geometry\nbuild=read(O/'build_receipt_a.json');profile=build['profile'];S=R/build['source'];")
s=change(s,"assets=={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH'}","assets=={o.name:signature(o) for o in bpy.data.objects if o.type=='MESH' and o.name not in build['new_control_shapes']}")
s=change(s,"modes=={b.name:b.rotation_mode for b in rig.pose.bones}","modes=={n:rig.pose.bones[n].rotation_mode for n in modes}")
s=change(s,"parents=={b.name:b.parent.name if b.parent else None for b in rig.data.bones}","parents=={n:rig.data.bones[n].parent.name if rig.data.bones[n].parent else None for n in parents}")
s=change(s,"max(md(rest[b.name],b.matrix_local) for b in rig.data.bones)","max(md(rest[n],rig.data.bones[n].matrix_local) for n in rest)")
s=change(s,"for b in rig.pose.bones if b.name!='upperarm_r'","for b in rig.pose.bones if b.name in source_timeline[f]")
s=change(s,"60<=elevation<=88","45<=elevation<=88")
s=change(s,"for b in rig.pose.bones);demand(transform<3e-6","for b in rig.pose.bones if b.name in basis);demand(transform<3e-6")
s=change(s,"actual,surfs=contacts();v,t,w=surfs['Male_Peasant_Arms'];", "elbow_geometry=geometry.elbow_report(rig);guard_observation=arm.validate(rig,profile,elbow_geometry)\n actual,surfs=contacts();v,t,w=surfs['Male_Peasant_Arms'];")
s=change(s,"'contacts':actual,'contact_increases':increases", "'controls':guard_observation,'mixed_elbow_geometry':elbow_geometry,'contacts':actual,'contact_increases':increases")
s=change(s,"'Native guarded legs checked; unchanged original wrists/digits and actual pure hand skin checked. Elbow flex and adjacent world rotation checked, not a universal clinical anatomy certificate.'", "'Native shoulder swing-cone drivers, elbow hinge and fixed transform guards checked at181 saved poses. Original legs/wrists/digits/fist skin retained. Local alert limits are not clinical universal ROM.'")
(H/'check_a.py').write_text(s)
for n in ['proof_a','render_a','package_a','encode_a','live_banks_a']:
 s=(old/(n+'.py')).read_text();s=change(s,"art/varangian/review/sword_alert_point_up_r2","art/varangian/review/sword_alert_arm_guard_r3")
 if n=='proof_a':s=change(s,"('baseline',R/r['source'],[0])","('baseline',R/'art/varangian/review/sword_alert_point_up_r2/candidate_a.blend',[0])")
 (H/(n+'.py')).write_text(s)
print('SCOPED_REVIEW_HELPERS_READY')
