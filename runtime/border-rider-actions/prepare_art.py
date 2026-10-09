"""Package only the hash-verified complete R138 action bank. No model edits."""
from pathlib import Path
import json,hashlib,sys,shutil,math
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;S=R/'art/border_rider/game_ready_r138';sys.path.insert(0,str(S))
import export_support as ex
def main():
 bank=json.loads((S/'inputs.json').read_bytes());out=O/'assets';out.mkdir(exist_ok=True);proof=[]
 for a in bank['actions']:
  key=a['id'];raw=ex.raw_receipt(S/'_work/raw'/key,a,ex.sha(S/'render.py'),ex.sha(S/'inputs.json'));assert raw,'Missing raw '+key
  finished=ex.finished_receipt(S/'_work/finished'/key,S/'_work/raw'/key/'frames.json',ex.sha(S/'finish.py'));assert finished,'Missing finished '+key
  layers=ex.packed_receipts(S/'_work/atlas'/key,S/'_work/finished'/key/'frames.json',a['samples']*8);assert layers,'Missing packed '+key
  for layer,m in zip(['lower','upper'],layers):
   src=S/'_work/atlas'/key/layer;dst=out/key/layer;dst.mkdir(parents=True,exist_ok=True)
   files=['frames.tsv']+[p[f] for p in m['pages'] for f in ['file','mask']]
   for f in files:shutil.copyfile(src/f,dst/f);assert ex.sha(src/f)==ex.sha(dst/f)
  proof.append(dict(action=key,phases=a['samples'],source_sha256=a['candidate_sha256'],raw_receipt_sha256=ex.sha(S/'_work/raw'/key/'frames.json'),finished_receipt_sha256=ex.sha(S/'_work/finished'/key/'frames.json'),atlas_sha256=[ex.sha(S/'_work/atlas'/key/l/'manifest.json') for l in ['lower','upper']]))
 (out/'catalog.tsv').write_text(''.join(f"{a['id']}\t{a['samples']}\t{a['duration_seconds']}\n" for a in bank['actions']))
 anchors=json.loads((O/'evidence/seat-anchors.json').read_bytes())['anchors'];lines=[]
 for key,points in anchors.items():
  for facing in range(8):
   angle=math.radians((3-facing)*45);c,s=math.cos(angle),math.sin(angle)
   for phase,(x,y,z) in enumerate(points):
    px=(c*x-s*y)*57.37;py=(.5*(s*x+c*y)+math.sqrt(.75)*z)*57.37
    lines.append(f'{key}\t{phase}\t{facing}\t{px:.9f}\t{py:.9f}\n')
 (out/'anchors.tsv').write_text(''.join(lines))
 game=Path(r'C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
 (out/'preview.sha256').write_text(ex.sha(game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll')+'\n')
 (O/'evidence/export-package.json').write_text(json.dumps(dict(schema=1,export_inputs_sha256=ex.sha(S/'inputs.json'),actions=proof,actions_count=len(proof),author_source_approvals_preserved=True,base='Bay/ChiRho',variants_exported=False,disease_exported=False,installed=False),indent=2)+'\n')
 (out/'sha256.tsv').write_text(''.join(f'{ex.sha(p)}\t{p.relative_to(out).as_posix()}\n' for p in sorted(out.rglob('*')) if p.is_file() and p.name!='sha256.tsv'))
 print('VERIFIED PACKAGED',len(proof),'actions',sum(p.stat().st_size for p in out.rglob('*') if p.is_file()),'bytes')
if __name__=='__main__':main()
