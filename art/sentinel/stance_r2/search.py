import sys,json,math
from pathlib import Path
import bpy
from mathutils import Matrix,Vector,Quaternion
from mathutils.bvhtree import BVHTree
HERE=Path(__file__).resolve().parent;sys.path.insert(0,str(HERE))
import standing as s
rig=s.rig;p=s.p;dest=s.dest
bpy.data.objects['Shared_Humanoid_Height'].rotation_euler.z=0;bpy.context.view_layer.update()
base=p.clone();base.rotate('upperarm_r',Quaternion(s.right_out,-s.forward_tilt));base.rotate('upperarm_r',Quaternion(s.right_axis,-s.right_tilt))
o=bpy.data.objects['Male_Peasant_Arms'];names={g.index:g.name for g in o.vertex_groups};groups={'lowerarm_r','hand_r'}|{n for n in names.values() if n.endswith('_r') and any(n.startswith(d) for d in ['index','middle','ring','pinky','thumb'])};ids={v.index for v in o.data.vertices if v.groups and names[max(v.groups,key=lambda g:g.weight).group] in groups};assert len(ids)>100
def tree(name,ids=None):
    o=bpy.data.objects[name];ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();me.calc_loop_triangles();assert ids is None or len(me.vertices)==len(o.data.vertices)
    tri=[tuple(t.vertices) for t in me.loop_triangles if ids is None or all(i in ids for i in t.vertices)];assert tri
    tr=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],tri,all_triangles=True);ev.to_mesh_clear();return tr
quiver=tree('Sentinel_Hip_Quiver');torso=[tree(n) for n in ['Male_Peasant_Body','Byzantine_Quilted_Cuirass']]
def rotate_toward(p,axis,angle,toward):
    rad=math.radians(abs(angle));v=p.axis('upperarm_r',1)
    if (Quaternion(axis,rad)@v).dot(toward)<v.dot(toward):rad=-rad
    if angle<0:rad=-rad
    p.rotate('upperarm_r',Quaternion(axis,rad))
rows=[];solutions=[]
for out in [0,4,8,12,16]:
 for forward in [-20,-12,-6,0,6,12,20]:
    p=base.clone();rotate_toward(p,-dest['dep'],out,-dest['lat']);rotate_toward(p,-dest['lat'],forward,-dest['dep'])
    for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update()
    frame=s.ge.hand_world_frame(rig,'r');axis=(rig.matrix_world.to_3x3()@p.axis('lowerarm_r',1)).normalized();current=-frame['palm'];wanted=(rig.matrix_world.to_3x3()@(-dest['lat'])).normalized();a=(current-axis*current.dot(axis)).normalized();b=(wanted-axis*wanted.dot(axis)).normalized();roll=math.atan2(axis.dot(a.cross(b)),a.dot(b));p.rotate('lowerarm_r',Quaternion(p.axis('lowerarm_r',1),roll))
    for n,m in p.basis().items():rig.pose.bones[n].matrix_basis=m
    bpy.context.view_layer.update();tr=tree('Male_Peasant_Arms',ids);row={'outward_deg':out,'forward_deg':forward,'quiver_pairs':len(tr.overlap(quiver)),'torso_pairs':sum(len(tr.overlap(t)) for t in torso),'score':out*out+forward*forward};rows.append(row)
    if not row['quiver_pairs'] and not row['torso_pairs']:solutions.append(row)
assert solutions,rows
best=min(solutions,key=lambda r:r['score']);(HERE/'clearance_trials.json').write_text(json.dumps({'rows':rows,'chosen':best,'selection_vertices':len(ids),'scope':'Static right forearm and hand versus actual torso/quiver; source-relative shoulder rotations bounded to 16 outward / 20 forward-back.'},indent=2));(HERE/'fit_parameters.json').write_text(json.dumps({'right_outward_deg':best['outward_deg'],'right_forward_deg':best['forward_deg']},indent=2));print('## selected small source-relative shoulder adjustment',best,flush=True)
