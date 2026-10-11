"""R152B: fit ribbon edges as well as center, avoiding the chest clasp."""
from pathlib import Path
code=(Path(__file__).resolve().parent/'body_sling.py').read_text()
changes={"BODY_NAMES=('BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth')":"BODY_NAMES=('BR_R89_Display_Warrior_Part_Upper','BR_R89_Loop_Fitted_Cloth','BR_R89_Chest_Clasp')", "[-35,1.99],[0,1.90],[40,1.80]":"[-35,1.95],[0,1.83],[40,1.76]", "BODY_KNOTS[-1,0],73)":"BODY_KNOTS[-1,0],145)", "'torso_wrap_sections':73":"'torso_wrap_sections':145", "vertices,faces=ribbon(centerline,normal);rings=[];ringfaces=[]":"vertices,faces=ribbon(centerline,normal);vertices=fit_edges(vertices,rot,off,trees,145);rings=[];ringfaces=[]"}
for old,new in changes.items():
 assert code.count(old)==1,old
 code=code.replace(old,new)
exec(compile(code,str(Path(__file__).resolve().parent/'body_sling.py'),'exec'))

def fit_edges(vertices,rot,off,trees,sections):
 result=vertices.copy()
 for section in range(8,8+sections):
  for corner,b in enumerate((-1,1,1,-1)):
   index=section*4+corner;local=rot.T@(result[index]-off);radial=local-np.array([0.,-.20,local[2]]);theta=math.degrees(math.atan2(radial[0],-radial[1]));point,n,surface=surface_point(theta,float(local[2]),trees);result[index]=rot@(point+n*(.006+b*.002))+off
 return result
