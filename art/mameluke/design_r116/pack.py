from pathlib import Path
import sys,json
import media
H=Path(__file__).parent;style=sys.argv[1];data=json.loads((H/f'{style}_clock_render_resumed.json').read_text());root=Path('C:/CodexArtReviews/shcde-mameluke-r116');out=root/style;rows=data['images'];deliver=[]
for weapon in ['saber','lance']:
 for aim in [0,6]:
  frames=[r for r in rows if r['kind']=='loop' and r['weapon']==weapon and r['aim']==aim];assert len(frames)==40;deliver.append(media.clip(frames,out/f'{weapon}_aim{aim}.webp',[100]*40));deliver.append(media.sheet([{**r,'label':f'shot {r["shot_index"]} gait {r["gait_index"]}'} for r in frames],out/f'{weapon}_aim{aim}_chronology.webp',8,140))
 frames=[r for r in rows if r['kind']=='held_draw' and r['weapon']==weapon];assert len(frames)==8;deliver.append(media.clip(frames,out/f'{weapon}_held_draw.webp',[100]*8))
 proofs=[r for r in rows if r['kind']=='proof' and r['weapon']==weapon];assert len(proofs)==16;deliver.append(media.sheet([{**r,'label':f'aim {r["aim"]} {r["view"]}'} for r in proofs],out/f'{weapon}_eight_aims.webp',8,220))
 for row in proofs:deliver.append(media.still(row['path'],out/('proof_'+Path(row['path']).stem+'.webp')))
(H/f'{style}_delivery.json').write_text(json.dumps({'source':data,'deliverables':deliver,'review':str(root)},indent=2)+'\n');media.cleanup(rows,root,H/f'{style}_cleanup.json');print('Verified and packed',style)
