from pathlib import Path
p=Path(__file__).with_name('author.py')
exec(compile(p.read_text().split('for n in skinFields:staticSkin[n]=np.array(rig.pose.bones[n].matrix)\npredicted=')[0],str(p),'exec'))
print('## Source calibrated sockets',json.dumps({s:sockets[s].tolist() for s in 'lr'}),flush=True)
print('## Source calibrated palms',json.dumps({s:sourceHands[s][0].tolist() for s in 'lr'}),flush=True)
print('## Native limits',json.dumps({s:{key:[float(models[s].lo[k]*180/math.pi),float(models[s].hi[k]*180/math.pi)] for k,key in enumerate([str(p) for p in models[s].params])} for s in 'lr'}),flush=True)
