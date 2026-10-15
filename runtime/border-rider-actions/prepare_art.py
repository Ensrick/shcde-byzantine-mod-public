"""Package only a complete corrected R164 action bank into a fresh owned folder."""
from pathlib import Path
import json,hashlib,sys,shutil,math,argparse
R=Path(__file__).resolve().parents[2];O=Path(__file__).resolve().parent;S=R/'art/border_rider/production/r164';sys.path.insert(0,str(S))
import export_support as ex
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--game',required=True);ap.add_argument('--out',required=True);args=ap.parse_args();out=Path(args.out).resolve();game=Path(args.game).resolve()
 assert out.is_relative_to(O) or out.is_relative_to(S),'Package must stay within the owned component or production folder'
 assert not out.exists(),'Use a fresh package folder; do not overwrite the historical failed assets'
 bank=json.loads((S/'inputs.json').read_bytes());assert len(bank['actions'])==29
 audit=json.loads((S/'layer-audit.json').read_bytes());assert audit['complete_bank'] and audit['upper_pixels_in_lower']==0 and audit['inputs_sha256']==ex.sha(S/'inputs.json') and audit['exporter_sha256']==ex.sha(S/'render.py'),'Full current layer audit required before packaging'
 # Validate every block before creating or copying any package. A completed
 # forward pilot or an old R138 atlas must never be treated as a complete unit.
 for a in bank['actions']:
  assert ex.raw_receipt(S/'_work/raw'/a['id'],a,ex.sha(S/'render.py'),ex.sha(S/'inputs.json')),'Missing current raw '+a['id']
  assert ex.finished_receipt(S/'_work/finished'/a['id'],S/'_work/raw'/a['id']/'frames.json',ex.sha(S/'finish.py')),'Missing current finish '+a['id']
  assert ex.packed_receipts(S/'_work/atlas'/a['id'],S/'_work/finished'/a['id']/'frames.json',a['samples']*8),'Missing current atlas '+a['id']
 out.mkdir();proof=[]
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
 lines=[]
 for a in bank['actions']:
  if not a['id'].startswith(('standing_aim_','moving_aim_')):continue
  raw=json.loads((S/'_work/raw'/a['id']/'frames.json').read_bytes())
  for f in raw['frames']:
   px,py=f['seat_anchor_px'];lines.append(f"{a['id']}\t{f['phase_index']}\t{f['horse_facing']}\t{px:.9f}\t{py:.9f}\n")
 (out/'anchors.tsv').write_text(''.join(lines))
 (out/'preview.sha256').write_text(ex.sha(game/'BepInEx/plugins/ByzantinePreview/ByzantinePreview.dll')+'\n')
 (out/'layer-contract.tsv').write_text('schema\tborder-rider-layers-r164/1\ncomplete_actions\t29\nisolation\tcamera-ray-after-evaluation\nupper_pixels_in_lower\t0\nanchor_families\tstanding+moving\ninputs_sha256\t'+ex.sha(S/'inputs.json')+'\n')
 (out/'export-package.json').write_text(json.dumps(dict(schema=2,export_inputs_sha256=ex.sha(S/'inputs.json'),layer_audit_sha256=ex.sha(S/'layer-audit.json'),actions=proof,actions_count=len(proof),author_source_approvals_preserved=True,base='Bay/ChiRho',variants_exported=False,disease_exported=False,installed=False),indent=2)+'\n')
 (out/'sha256.tsv').write_text(''.join(f'{ex.sha(p)}\t{p.relative_to(out).as_posix()}\n' for p in sorted(out.rglob('*')) if p.is_file() and p.name!='sha256.tsv'))
 print('VERIFIED PACKAGED',len(proof),'actions',sum(p.stat().st_size for p in out.rglob('*') if p.is_file()),'bytes')
if __name__=='__main__':main()
