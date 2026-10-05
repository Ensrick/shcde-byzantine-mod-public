"""Small reachable carry-through region, constrained by both actual arm chains.

Use only elbow/grip branches observed in the diagnostic circle auditions. This
does not loosen contacts, positive hinges, wrist angles or palm tolerances.
"""
from pathlib import Path
import bpy,json
regionFile=Path(__file__).resolve();root=regionFile.parent;regionSource=bpy.data.filepath;probe=(root/'analytic_free_grip_probe.py').read_text();results=[]
regionTrials=globals().get('REGION_TRIALS',[(180,-.26,.30),(180,-.30,.30),(180,-.26,.35),(180,-.30,.35),(180,-.22,.30)])
for regionAngle,forward,height in regionTrials:
 bpy.ops.wm.open_mainfile(filepath=regionSource)
 code=probe.replace("bodyDelta@Vector((.02,-.35,.30))",f"bodyDelta@Vector((.02,{forward},{height}))")
 injection=[]
 marker="q=bodyDelta@Quaternion(Vector(data['frames'][0]['arms']['l']['body_frame']['out']),math.pi)"
 replacement=marker.replace('math.pi)',f'math.radians({regionAngle}))')
 injection.append(f'assert code.count({marker!r})==1')
 injection.append(f'code=code.replace({marker!r},{replacement!r})')
 for a,b in [("for gripturn in range(0,360,15):","for gripturn in ([165,180,195,210,225] if s=='l' else [30,45,60,75,90,105,120]):"),("degrees in range(0,360,15)","degrees in ([150,165,180,195,210,225,240] if s=='l' else [105,120,135,150,165,180,195,255,270,285,300,315,330,345])")]:
  injection.append(f'code=code.replace({a!r},{b!r})')
 code=code.replace("exec(compile(code,str(p),'exec'))",'\n'.join(injection)+"\nexec(compile(code,str(p),'exec'))")
 exec(compile(code,str(root/'analytic_free_grip_probe.py'),'exec'),{'__file__':str(root/'analytic_free_grip_probe.py'),'__name__':'__main__'})
 report=json.loads((root/'analytic_free_grip_report.json').read_text());out=root/f'analytic_goal_{regionAngle}_{round(-forward*100):02d}_{round(height*100):02d}.json';out.write_text(json.dumps(report,indent=2))
 result={'body_relative_pivot':[.02,forward,height],'arm_relative_swing_deg':regionAngle,'report':out.name,'acceptable_counts':{s:report['arms'][s]['acceptable_count'] for s in 'lr'}};results.append(result)
 print('## Reachable region trial',json.dumps(result),flush=True)
 (root/globals().get('REGION_RESULT','analytic_goal_search_report.json')).write_text(json.dumps({'scope':'isolated endpoint region only; motion and visual review pending','trials':results},indent=2))
 if all(result['acceptable_counts'].values()):break
