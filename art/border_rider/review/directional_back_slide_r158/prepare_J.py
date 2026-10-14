"""One smooth torso-turn back slide; no per-pose axes or original actor changes."""
from pathlib import Path
O=Path(__file__).resolve().parent
s=(O/'build_standing_aim_3_B.py').read_text()
old='read.frame(691+j*.5);axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);'
new='read.frame(691+j*.5);axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis);rear_slide=.15*math.sin(min(abs(math.radians(yaw)),math.pi)/2)**2;target=bearing+axis*((1.965-bearing[2])/axis[2])+np.array([0.,rear_slide,0.]);axis=target-bearing;axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);'
assert s.count(old)==1
s=s.replace(old,new).replace('standing_aim_3_B.','standing_aim_3_J.').replace('standing_aim_3_B_','standing_aim_3_J_').replace('R158B.blend','R158J.blend')
s=s.replace("'height_offset_m': 0", "'height_offset_m':0,'rearward_slide_m':.15,'slide_gate':'sin squared of half continuous torso yaw'")
s=s.replace('Continuous unwrapped torso yaw with smooth back-hemisphere saturation;', 'Continuous unwrapped torso yaw, smooth back-hemisphere saturation and one whole-action rearward slide driven by torso turn;')
target=O/'build_standing_aim_3_J.py';assert not target.exists();compile(s,str(target),'exec');target.write_text(s,encoding='utf-8')
for role in ('audit','render'):
    s=(O/(role+'_standing_aim_3_B.py')).read_text().replace('standing_aim_3_B.','standing_aim_3_J.').replace('standing_aim_3_B_','standing_aim_3_J_').replace('render_standing_aim_3_B','render_standing_aim_3_J')
    target=O/(role+'_standing_aim_3_J.py');assert not target.exists();compile(s,str(target),'exec');target.write_text(s,encoding='utf-8')
print('J complete-action source ready; B failure remains frozen, source actors untouched.')
