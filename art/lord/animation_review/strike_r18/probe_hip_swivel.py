"""Small knee-plane trials for the two rear-waist skirt contacts."""
from pathlib import Path
import bpy,json,math,sys
from mathutils import Matrix,Vector,Quaternion
F=Path(__file__).resolve();ART=F.parents[3];sys.path.insert(0,str(ART/'tools'));import gear_kit as gk
ROOT=Path('D:/CodexArtBackups/lord-attack-r18/complete_diagonal');rig=bpy.data.objects['Shared_Humanoid_CC0_Rig'];scene=bpy.context.scene;skirt=bpy.data.objects['Lord_R12_Articulated_Lamellar_Skirt'];pants=bpy.data.objects['Male_Peasant_Legs'];records=[]
def axes(primary,lateral):
 d=Vector(primary).normalized();w=Vector(lateral)-d*Vector(lateral).dot(d);w.normalize();return Matrix((w,d.cross(w),d)).transposed()
for f in (24,44):
 for angle in (-8,-4,0,4,8):
  scene.frame_set(f);bpy.context.view_layer.update();s='l';up=rig.pose.bones['thigh_'+s];lower=rig.pose.bones['calf_'+s];foot=rig.pose.bones['foot_'+s];S=up.head.copy();W=foot.head.copy();footQ=foot.matrix.to_quaternion()
  A,B,C=[rig.data.bones[n+'_'+s].head_local for n in ['thigh','calf','foot']];a=(B-A).length;b=(C-B).length;restU=(B-A).normalized();restL=(C-B).normalized();restH=restU.cross(restL).normalized();restFlex=restU.angle(restL)
  d=W-S;D=d.length;u=d.normalized();x=(a*a-b*b+D*D)/(2*D);pole=Vector((math.sin(math.radians(angle)),-math.cos(math.radians(angle)),0));v=(pole-u*pole.dot(u)).normalized();E=S+u*x+v*math.sqrt(max(0,a*a-x*x));U=(E-S).normalized();L=(W-E).normalized();H=U.cross(L).normalized();flex=U.angle(L)
  qr=rig.data.bones['thigh_'+s].matrix_local.to_quaternion();lr=rig.data.bones['calf_'+s].matrix_local.to_quaternion();q=(axes(U,H)@axes(restU,restH).inverted()).to_quaternion()@qr;up.matrix=Matrix.LocRotScale(S,q,up.matrix.to_scale());bpy.context.view_layer.update();lq=Quaternion(H,flex-restFlex)@q@qr.inverted()@lr;lower.matrix=Matrix.LocRotScale(lower.head,lq,lower.matrix.to_scale());bpy.context.view_layer.update();foot.matrix=Matrix.LocRotScale(foot.head,footQ,foot.matrix.to_scale());bpy.context.view_layer.update()
  pairs=gk.world_bvh(skirt).overlap(gk.world_bvh(pants));row=dict(frame=f,knee_plane_deg=angle,pairs=len(pairs),faces=sorted(set(a for a,b in pairs)),foot_error_m=(foot.head-W).length);records.append(row);print('## hip swivel',row,flush=True)
(ROOT/'hip_swivel_probe.json').write_text(json.dumps(records,indent=2))
