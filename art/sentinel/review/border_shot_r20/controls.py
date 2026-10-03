"""Adverse controls for the actual geometry and anatomical checks."""
import importlib.util,json,math
from pathlib import Path
from mathutils import Matrix,Vector,Quaternion
HERE=Path(__file__).resolve().parent
sp=importlib.util.spec_from_file_location('r20_a',HERE/'adapt.py');a=importlib.util.module_from_spec(sp);sp.loader.exec_module(a)
sp=importlib.util.spec_from_file_location('r20_g',HERE/'geometry.py');g=importlib.util.module_from_spec(sp);sp.loader.exec_module(g);v=g.v
sen=a.setup();sel=v.c.regions(sen);perm=v.seam_permissions(sen);rows=a.frames(sen)
p=sen.pose0;wr=p.head('hand_l');el=p.head('lowerarm_l');mcp=sum((p.head(n+'_01_l') for n in ('index','middle','ring','pinky')),Vector())/4
rest=p.m['hand_l'].to_quaternion();sen.grip['l']['straight']=rest.inverted()@(mcp-wr).rotation_difference((wr-el).normalized())@rest
raw=json.loads((HERE/'initial_transfer.json').read_text())['frames'][20]
bad=a.br.Pose(sen.rig).fk({n:Matrix(m) for n,m in raw['basis'].items()});sen.apply(bad);contact=v.check(sen,sel,perm)[0]
hits=sum(sum(r['surface_pairs'].values())+sum(r['contained_points'].values()) for r in contact.values());assert hits>0
half=rows[20]['pose'].clone();half.rotate('hand_l',Quaternion(half.axis('lowerarm_l',1),math.pi));wrist=v.joint_report(sen,half)
assert abs(wrist['l']['wrist_physical_twist_deg'])>150
sen.apply(rows[0]['pose']);co,tr,w=v.c.evaluated(sen,'Byzantine_Quilted_Cuirass');tree,receipt=v.closed_volume(co,tr)
outside=Vector((-10,-10,-10));assert not v.inside(tree,outside)
head,htr,w=v.c.evaluated(sen,'CC0_Head_Only');h,hr=v.closed_volume(head,htr);center=sum(head,Vector())/len(head);assert v.inside(h,center)
a.write('negative_controls.json',{'source_direct_transfer_detected':hits,'source_direct_transfer_checks':contact,
    'wrist_half_turn_detected_deg':wrist['l']['wrist_physical_twist_deg'],'outside_closed_mesh_rejected':True,'actual_head_center_detected_inside':True,
    'note':'These detect the diagnosed failures. Numerical checks do not establish convincing motion.'})
print('## Controls detected source contacts / wrist half-turn; outside/inside tests passed',flush=True)
