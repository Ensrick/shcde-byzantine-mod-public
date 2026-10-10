"""Hoplite-only closer view; scope correction and frozen source, no fitting edit."""
import json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[3];OUT=H/'out';OUT.mkdir(parents=True,exist_ok=True)
source=ROOT/'art/hoplite/actions/dig_equipped_shared_r48/out/hoplite_equipped_dig.blend';digest=hashlib.sha256(source.read_bytes()).hexdigest();assert digest=='dc99fcbd9d86e9742105bed87273f6b251dc0d81a09eb0a48fd072633d0519c0'
quote="I didn't ask you to do the sentinel or vanguard. Thanks for showing me it works though. The back position for the hoplites shield is hard to see, it's floating on  the vanguard and sentinel. I have agents who will handle the vanguard and sentinel."
r={'schema':'hoplite_r49_close_shield_review/1','request':quote,'scope':'Hoplite back shield visibility and fit inspection only; other units left to their own agents.','source':{'path':source.relative_to(ROOT).as_posix(),'sha256':digest},'approved_motion_preserved':True,'allowed':'Review cameras/output only, no scene save or geometry/pose/timing change.','receiver_feedback':'R48 other-unit motion transfer demonstrations accepted as useful, their shield fittings reported floating; equipment fits not approved and no further receiver work in this chat.','installed':False}
(H/'inputs.json').write_text(json.dumps(r,indent=2)+'\n',encoding='utf-8')
line=b'2026-10-09 Sol Hoplite R49 CLAIM: Author limits this chat to Hoplite; Vanguard/Sentinel fitting belongs to their own agents. Preserve approved R47 digging and immutable R48 equipped scene; render clear close side/rear shield views only. R48 collision-free receiver checks did not establish attached-looking fit. Own art/hoplite/review/back_shield_r49 and fresh R48/out/r49_shield_* render outputs; no other-unit edits or game writes.'
p=ROOT/'WORK_LOG.md'
if line not in p.read_bytes().splitlines():
 with p.open('ab') as f:f.write(b'\n'+line+b'\n')
