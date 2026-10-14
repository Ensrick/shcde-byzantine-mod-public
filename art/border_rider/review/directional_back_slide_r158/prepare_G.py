"""Test one constant anatomical-back allowance over the entire native path."""
from pathlib import Path
O=Path(__file__).resolve().parent
prefix=(O/'build_standing_aim_3_B.py').read_text();prefix=prefix[:prefix.index('guides=[];bands=[]')]
tail=(O/'probe_path_E.py').read_text();tail=tail[tail.index("guide=mesh('R158_Probe_Guide'"):]
tail=tail.replace("rows=[]", "rows=[]\namounts=(0.,.04,.06,.08,.10)\nresults=[]")
start=tail.index('for phase in (691,711,721,724,731,741,751,773,781,810):')
end=tail.index("(O/'path_probe_E.json')",start)
block=tail[start:end]
old="axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);"
assert block.count(old)==1
new="axis=np.array([filtered_x[j],filtered_y[j],1.]);axis/=np.linalg.norm(axis);target=bearing+axis*((1.965-bearing[2])/axis[2])+rot@np.array([0.,amount,0.]);axis=target-bearing;axis/=np.linalg.norm(axis);bottom=bearing-axis*((bearing[2]-lower_z)/axis[2]);"
block=block.replace(old,new)
indented='\n'.join(' '+line for line in block.splitlines())
tail=tail[:start]+"for amount in amounts:\n rows=[]\n"+indented+"\n results.append({'back_allowance_m':amount,'poses':rows,'hard_hit_phases':sum(bool(r['hits']) for r in rows)})\n"+tail[end:]
tail=tail.replace("'path_probe_E.json'", "'path_probe_G.json'").replace("'poses':rows", "'poses':rows",1)
tail=tail.replace("'settings':settings,'poses':rows", "'settings':settings,'trials':results")
tail=tail.replace("print('## R158 PATH PROBE E',json.dumps(rows),flush=True)","print('## R158 PATH PROBE G',json.dumps([{'amount':r['back_allowance_m'],'hit_phases':r['hard_hit_phases'],'hits':[(p['frame'],p['hits']) for p in r['poses'] if p['hits']]} for r in results]),flush=True)")
script=prefix+tail;compile(script,'probe_path_G.py','exec');(O/'probe_path_G.py').write_text(script,encoding='utf-8')
print('Prepared bounded whole-action anatomical-back offset test, never per-pose alternatives.')
