"""Targeted negative-probe regression: the old raise buried the forearm in the cuirass."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
exec(compile((HERE/'build.py').read_text(encoding='utf-8').split("out=HERE/'out'")[0],str(HERE/'build.py'),'exec'))
arms=bpy.data.objects[b2.ARMS_MESH];groups={g.index:g.name for g in arms.vertex_groups}
mask=np.array([bool(v.groups) and groups[max(v.groups,key=lambda g:g.weight).group] in {'lowerarm_r','hand_r',*b2.DIGITS} for v in arms.data.vertices]);assert sum(mask)>0
results={}
for pitch,state in [('level','melee'),('up','melee_up'),('down','melee_down')]:
 original=loadpose(read(HERE.parent/'b3'/f'{state}.json'),5)
 p,r=moved_arm(original,(-.045,-.015,0),pole_override=(-1,0,-.15));b1.apply_pose(ctx,p)
 r['forearm_cuirass_pairs']=b2.overlap_count(bpy.data.objects['Byzantine_Quilted_Cuirass'],arms,mask)
 r['elbow_world_m']=list(ctx.rig.matrix_world@ctx.rig.pose.bones['lowerarm_r'].head);results[pitch]=r
 print('RAISE_PROBE',pitch,r,flush=True)
write(HERE/'raise_probe.json',results)
