"""Additional actual upper-arm/chest surface diagnostic, including baseline.

Do not mistake lower-arm clearance for clearance of the whole limb. Record both
all upper-arm weighted triangles and the distal region beyond the shoulder
attachment. This is surface intersection evidence, not a containment certificate.
"""
from pathlib import Path
F=Path(__file__).resolve();p=F.parent.parent/'tilted_guard_r5.py';__file__=str(p)
exec(compile(p.read_text().split("\nif MODE=='build':")[0],str(p),'exec'))
__file__=str(F);ROOT=F.parent
from mathutils.bvhtree import BVHTree
meta=json.loads((ROOT/'refined_motion_report.json').read_text());assert sha(bpy.data.filepath)==meta['candidate_sha256']
ac.play(rig,bpy.data.actions[meta['action']]);skin=bpy.data.objects['Male_Peasant_Arms'];torso=bpy.data.objects['Lord_R14_Lamellar_Torso']
skin.hide_viewport=False;torso.hide_viewport=False;scene.frame_set(0);bpy.context.view_layer.update()
vertices,triangles=gk.world_mesh(skin);regions={}
for s in 'lr':
 group=skin.vertex_groups['upperarm_'+s].index
 weighted=np.array([sum(w.weight for w in v.groups if w.group==group)>.6 for v in skin.data.vertices])
 S=rig.data.bones['upperarm_'+s].head_local;E=rig.data.bones['lowerarm_'+s].head_local;axis=E-S
 t=np.array([(rig.matrix_world.inverted()@skin.matrix_world@v.co-S).dot(axis)/axis.length_squared for v in skin.data.vertices])
 distal=weighted & (t>.3)
 regions[s]={'all':triangles[np.all(weighted[triangles],axis=1)],'distal':triangles[np.all(distal[triangles],axis=1)]}
 assert all(len(v)>20 for v in regions[s].values()),('Empty upper-arm selection',s)
rows=[]
for f in range(0,89,2):
 scene.frame_set(f);bpy.context.view_layer.update();av,_=gk.world_mesh(skin);tree=gk.world_bvh(torso)
 row={'frame':f,'arms':{}}
 for s,r in regions.items():row['arms'][s]={n:len(BVHTree.FromPolygons(av.tolist(),v.tolist(),all_triangles=True).overlap(tree)) for n,v in r.items()}
 rows.append(row)
report={'scene_sha256':meta['candidate_sha256'],'coverage':'45 poses; weighted upper-arm surface intersections against actual chest; distal excludes proximal 30 percent shoulder attachment; no containment or continuous collision test','triangle_counts':{s:{n:len(v) for n,v in r.items()} for s,r in regions.items()},'baseline':rows[0],'max_pairs':{s:{n:max(row['arms'][s][n] for row in rows) for n in r} for s,r in regions.items()},'samples':rows,'author_review':'pending'}
(ROOT/'upper_arm_audit.json').write_text(json.dumps(report,indent=2));print('## Upper-arm surfaces',report['max_pairs'],flush=True)
