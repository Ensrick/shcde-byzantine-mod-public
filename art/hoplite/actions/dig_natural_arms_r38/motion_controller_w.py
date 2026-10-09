"""R38 W: common body/tool loaded lift, preserving the L arm workspace."""
import math
from mathutils import Matrix,Vector
def smooth(x):
    x=max(0,min(1,x));return x*x*(3-2*x)
def blend(A,B,u):
    M=A.to_quaternion().slerp(B.to_quaternion(),u).to_matrix().to_4x4();M.translation=A.translation.lerp(B.translation,u);return M
class ToolCycle:
    def __init__(self,poses,grasps,recipe):
        self.P=poses;self.G=grasps;self.R=recipe;self.times=recipe['phase_times'];self.right=Vector((math.cos(math.radians(-20)),math.sin(math.radians(-20)),0))
    def between(self,a,b,u):
        A,B=self.P[a],self.P[b]
        basis={n:blend(A['basis'][n],B['basis'][n],u) for n in A['basis']}
        return basis,blend(A['tool'],B['tool'],u),{s:A['elbows'][s].lerp(B['elbows'][s],u) for s in 'lr'}
    def sample(self,t):
        z=self.times
        if t<=z['shove']:
            u=smooth(t/z['shove']);B,T,E=self.between('windup','shove',u)
            return {'basis':B,'tool':T,'guides':E,'upright_deg':-self.R['start_upright_cotransform_deg']*(1-u),'cotransport':True,'phase':'shove'}
        if t<=z['lever']:
            u=smooth((t-z['shove'])/(z['lever']-z['shove']));B,_,E=self.between('shove','lever',u)
            T=self.P['shove']['tool'];pivot=(T@self.G['r']).translation;axis=T.to_3x3().col[2].normalized().cross(Vector((0,0,1))).normalized()
            T=Matrix.Translation(pivot)@Matrix.Rotation(math.radians(self.R['upper_pivot_lever_deg']*u),4,axis)@Matrix.Translation(-pivot)@T
            return {'basis':B,'tool':T,'guides':E,'phase':'lever'}
        if t<=z['lift']:
            if self.R['loaded_mode']!='common_spine01_transport' or any(self.R['loaded_lift_world_m']):raise ValueError('W requires common transport without independent tool translation')
            u=smooth((t-z['lever'])/(z['lift']-z['lever']));P=self.P['lever']
            return {'basis':P['basis'],'tool':P['tool'],'guides':P['elbows'],'upright_deg':-self.R['loaded_lift_cotransform_deg']*u,'cotransport':True,'phase':'loaded_lift'}
        if t<=z['toss']:
            u=smooth((t-z['lift'])/(z['toss']-z['lift']));P=self.P['lift'];return {'basis':P['basis'],'tool':P['tool'],'guides':P['elbows'],'upright_deg':-self.R['toss_torso_rise_deg']*u,'yaw_deg':self.R['side_toss_yaw_deg']*u,'cotransport':True,'phase':'side_toss'}
        if t<=z['unwind']:
            u=1-smooth((t-z['toss'])/(z['unwind']-z['toss']));P=self.P['lift'];return {'basis':P['basis'],'tool':P['tool'],'guides':P['elbows'],'upright_deg':-self.R['toss_torso_rise_deg']*u,'yaw_deg':self.R['side_toss_yaw_deg']*u,'cotransport':True,'phase':'empty_unwind'}
        if t<=z['return']:
            u=smooth((t-z['unwind'])/(z['return']-z['unwind']));B,T,E=self.between('lift','start',u);return {'basis':B,'tool':T,'guides':E,'phase':'empty_return','terminal':u}
        P=self.P['start'];return {'basis':P['basis'],'tool':P['tool'],'guides':P['elbows'],'phase':'empty_reset','terminal':1.0}
