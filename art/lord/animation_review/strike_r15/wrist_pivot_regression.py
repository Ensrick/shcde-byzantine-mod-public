"""Independent wrist flex/deviation must not move its anatomical joint."""
from pathlib import Path
p=Path(__file__).with_name('twist_axis_regression.py');code=p.read_text()
code=code.replace("['Forearm']","['Wrist']").replace('pb.rotation_euler=(0,math.radians(angle),0)','pb.rotation_euler=(math.radians(angle),0,0)')
code=code.replace('[-60,0,60]','[-10,0,10]').replace("'wrist_axis_distance_mm':((W-E)-axis*(W-E).dot(axis)).length*1000","'hand_vs_wrist_pivot_mm':(W-pb.head).length*1000")
code=code.replace('Forearm twist orbits the wrist','Wrist rotation orbits the hand joint').replace('twist_axis_regression.json','wrist_pivot_regression.json').replace('Forearm axial position invariance','Wrist pivot position invariance')
exec(compile(code,str(p),'exec'))
