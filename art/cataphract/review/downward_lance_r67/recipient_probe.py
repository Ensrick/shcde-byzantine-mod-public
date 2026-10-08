from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parents[3]
W=Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/downward_lance_r67');W.mkdir(parents=True,exist_ok=True)
driver=R/'art/cataphract/review/mace_swing_r55/melee.py'
code=driver.read_text(encoding='utf-8').split("if MODE == 'axes':")[0]
code=code.replace("H = Path(__file__).resolve().parent; R = H.parents[3]",'H=NEW_H;R=NEW_R').replace("W = Path('D:/CodexScratch/shcde-byzantine-mod/cataphract/mace_swing_r55'); W.mkdir(parents=True, exist_ok=True)",'W=NEW_W')
ns={'__file__':str(driver),'NEW_H':H,'NEW_R':R,'NEW_W':W};exec(compile(code,str(driver),'exec'),ns)
globals().update({k:v for k,v in ns.items() if k not in ['__file__','H','R','W','code','ns']})

d=json.loads((H/'donor_samples.json').read_text(encoding='utf-8'));seat=(horse.matrix_world@horse.pose.bones['Torso2'].matrix).inverted()
rows={n:{'head':list(seat@(rig.matrix_world@rig.pose.bones[n].head)),'tail':list(seat@(rig.matrix_world@rig.pose.bones[n].tail)),'rest':list(map(list,rig.data.bones[n].matrix_local)),'basis':list(map(list,base[n]))} for n in d['rest_bones']}
(H/'recipient_probe.json').write_text(json.dumps({'bones':rows,'palm':list(seat@socket.matrix_world.translation),'mace_axis':list(MACE_AXIS),'controls':rest_controls().tolist(),'setup':setup},indent=2),encoding='utf-8')
print('## Cat geometry',json.dumps({n:rows[n]['head'] for n in ['pelvis','upperarm_r','lowerarm_r','hand_r']}),'palm',list(seat@socket.matrix_world.translation),flush=True)
