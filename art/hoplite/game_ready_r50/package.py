"""Finish, pack and validate the Hoplite-only candidate, preserving action contracts."""
import argparse,csv,hashlib,json,shutil,subprocess,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[2];data=json.loads((H/'inputs.json').read_bytes());OUT=Path(data['external_out']);UNIT=OUT/'package/units/Hoplite'
TRACKS={'body_pikeman':1270,'body_pikeman_alert':240,'body_pikeman_rest':256,'body_pikeman_dig':480,'body_pikeman_run':128,'body_pikeman_ladder':96,'body_pikeman_attack':2304,'body_pikeman_combat':2304}
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(cmd,log):
 assert not log.exists(),log
 with log.open('wb') as f:subprocess.run(cmd,cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True,creationflags=subprocess.CREATE_NO_WINDOW)
ap=argparse.ArgumentParser();ap.add_argument('--pattern');ap.add_argument('--beard');ap.add_argument('--finalize',action='store_true');a=ap.parse_args()
if a.pattern:
 pattern=a.pattern;beard=a.beard;work=OUT/'render'/pattern/beard;raw=work/'raw';groups=list(read(H/'sprite_config.json')['blocks'])+['dig_private']
 assert read(work/'body_export_complete.json')['ladder_metadata_finalized']
 for name in groups:
  doc=read(raw/name/'frames.json');assert not doc.get('smoke',False)
  if name=='dig_private':assert len(doc['frames'])==480 and doc['base_sha256']==data['approved_dig_scene']['sha256']
  else:
   assert doc['base_sha256']==data['patterns'][pattern]['sha256']
   for r in doc['frames']:
    p=(ROOT/'art/hoplite/actions'/r['source']['source']).resolve();assert sha(p)==r['source']['sha256']==data['inputs'][p.relative_to(ROOT).as_posix()]
 run([sys.executable,str(H/'finish.py'),'--raw',str(raw),'--out',str(work/'frames'),'--groups',*groups],work/'finish.log')
 # Native fallback slots use this motion too; the private track supplies substeps.
 source=work/'frames/dig_private';doc=read(source/'frames.json');dest=work/'frames/dig';dest.mkdir(exist_ok=True);legacy=[]
 for r in doc['frames']:
  if (r['phase']-1)%4:continue
  n=dict(r);phase=(r['phase']-1)//4;key=f'dig_p{phase+1:02}_f{r["facing"]}';n.update(key=key,block='dig',phase=phase+1,slot=f'body_pikeman-{482+phase*8+r["facing"]}',image=key+'.png',mask=key+'_m.png')
  for k in ('image','mask'):shutil.copy2(source/r[k],dest/n[k])
  legacy.append(n)
 assert len(legacy)==120;doc['frames']=legacy;doc['group']='dig';doc['file']='body_pikeman';(dest/'frames.json').write_text(json.dumps(doc,indent=1)+'\n',encoding='utf-8')
 run([sys.executable,str(ROOT/'runtime/preview/tools/build_preview_assets.py'),'--unit','Hoplite','--replace',str(work/'frames'),'--max-slot','2303','--out',str(work/'packed'),'--preserve-team-colour','--sprite-scale','.99','--team-mask-strength','1.0'],work/'pack.log')
 packed=work/'packed/Hoplite';assert {p.name for p in packed.iterdir()}==set(TRACKS)
 for name,count in TRACKS.items():assert read(packed/name/'manifest.json')['frames']==count,(name,count)
 # The ladder keeps its approved smaller scale, lean, rung compensation and alignment.
 ladder=packed/'body_pikeman_ladder';table=ladder/'frames.tsv';rows=list(csv.DictReader(table.open(encoding='utf-8'),delimiter='\t'));poses={int(r['slot'].rsplit('-',1)[1]):r for r in read(raw/'ladder_private/frames.json')['frames']}
 baseline=read(OUT/'baseline/tracks/body_pikeman_ladder/manifest.json');shift=baseline['ladderAlignmentR4']['screen_shift_x_px']
 for r in rows:
  r['ppu']=f'{64/.9:g}';m=poses[int(r['slot'])]['ladder_r3'];progress=m['progress'];correction=[m['native_rung_delta_px'][i]*progress/.9-m['baked_delta_px'][i] for i in (0,1)]
  for i,key in enumerate(('pivot_x','pivot_y')):r[key]=f'{float(r[key])-correction[i]/int(r["w" if i==0 else "h"]):.15g}'
  r['pivot_x']=f'{float(r["pivot_x"])-shift[int(r["slot"])%8]/(int(r["w"])*.9):.15g}'
 with table.open('w',newline='',encoding='utf-8') as f:writer=csv.DictWriter(f,fieldnames=list(rows[0]),delimiter='\t',lineterminator='\n');writer.writeheader();writer.writerows(rows)
 manifest=read(ladder/'manifest.json');manifest['framesSha256']=sha(table).upper();manifest['spriteScale']=.9
 for k in ('ladderR3','ladderAlignmentR4','ladderShadowR5'):manifest[k]=baseline[k]
 manifest['ladderShadowR5'].update(method='Native R50 Cycles RGBA; separate shadow layer omitted during finishing',repacked=True,all_frame_table_fields_identical=False,body_reference='current R50 native raw render; new shields and sleeve joins included')
 (ladder/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
 target=UNIT/'variants'/f'{pattern}_{beard}';assert not target.exists();target.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(packed,target);print('PACKED',pattern,beard,flush=True)
if a.finalize:
 expected=[f'{p}_{b}' for p in ('plain',*data['patterns']) for b in data['beards']]
 for b in data['beards']:shutil.copytree(UNIT/'variants'/f'chi_rho_{b}',UNIT/'variants'/f'plain_{b}')
 assert {p.name for p in (UNIT/'variants').iterdir()}==set(expected)
 for name in TRACKS:shutil.copytree(UNIT/'variants/chi_rho_clean'/name,UNIT/name)
 (UNIT/'appearances.txt').write_bytes(('hoplite_appearances/1\n'+''.join(f'{i}\t{k}\n' for i,k in enumerate(expected))).encode())
 shutil.copy2(Path(data['game'])/'BepInEx/plugins/ByzantinePreview/units/Hoplite/button.png',UNIT/'button.png')
 inventory={p.relative_to(UNIT).as_posix().replace('/','\\'):sha(p) for p in sorted(UNIT.rglob('*')) if p.is_file() and p.name!='assets.sha256'}
 (UNIT/'assets.sha256').write_bytes(''.join(f'{h}\t{p}\n' for p,h in inventory.items()).encode())
 info=read(OUT/'baseline/info.json');info['Version']='0.1.9';(OUT/'package/info.json').write_text(json.dumps(info,indent=2)+'\n',encoding='utf-8')
 print('PACKAGE COMPLETE',len(inventory),'files;',14*sum(TRACKS.values()),'variant frames',flush=True)
