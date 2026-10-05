"""Allow the hands' natural axial turn around a cylindrical mace haft.

A grip fixes the palm/socket and channel, not a rigid palm orientation around
the haft. Audition that missing degree of freedom with analytic arm lengths,
positive elbow hinges and independently evaluated equipped forearm surfaces.
"""
from pathlib import Path
p=Path(__file__).with_name('analytic_chain_probe.py');code=p.read_text()
code=code.replace("bodyDelta@Vector((.02,-.26,.03))","bodyDelta@Vector((.02,-.35,.30))")
start=code.index(' visualQ=q@sourceHands[s].to_quaternion();palmtarget=goal@socket[s]')
end=code.index(" records[s]={'wrist_target_rig'",start)
block=code[start:end]
block=block.replace('visualQ=q@sourceHands[s].to_quaternion();palmtarget=goal@socket[s]',"visualQ=Quaternion(goal.col[2].to_3d().normalized(),math.radians(gripturn))@q@sourceHands[s].to_quaternion();palmtarget=goal@socket[s]")
block=block.replace('degrees in range(0,360,10)','degrees in range(0,360,15)')
block=block.replace('candidates=[]','')
block=block.replace("'swivel_deg':degrees", "'grip_turn_deg':gripturn,'swivel_deg':degrees")
block=block.replace("records[s]={'unreachable_target':True,'wrist_distance_m':distance,'native_chain_length_m':a+b,'acceptable_count':0}","candidates.append({'grip_turn_deg':gripturn,'unreachable_target':True,'wrist_distance_m':distance,'native_chain_length_m':a+b})")
block=block.replace("acceptable=(not contacts", "envelope=(-.251<=measured['elbow_outside_m']<=.331 and -.071<=measured['elbow_forward_m']<=.351 and (measured['elbow_outside_m']>=0 or measured['elbow_forward_m']>.069))\n  acceptable=(envelope and not contacts")
code=code[:start]+" candidates=[]\n for gripturn in range(0,360,15):\n"+'\n'.join(' '+line for line in block.splitlines())+'\n'+code[end:]
code=code.replace("records[s]={'wrist_target_rig':list(wrist),'circle_radius_m':radius,'candidates':candidates,'acceptable_count':len(bestposes.get(s,[]))}","records[s]={'candidates':candidates,'acceptable_count':len(bestposes.get(s,[]))}")
code=code.replace('analytic_chain_report.json','analytic_free_grip_report.json').replace('Lord_R15_Analytic_Chain_Endpoint_ONLY','Lord_R15_Analytic_Free_Grip_Endpoint_ONLY')
exec(compile(code,str(p),'exec'))
