"""Snapshot observed game counters and exact installed bow PCMs. Never plays audio or starts the game."""
from pathlib import Path
import hashlib
import io
import json
import re
import struct
import sys
import wave
import os
from datetime import datetime, timezone
import numpy as np

ROOT=Path(__file__).resolve().parent
GAME=Path(os.environ.get('SHCDE_GAME_DIR',r'C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition'))
OUT=ROOT/'out/bow_audit';OUT.mkdir(parents=True,exist_ok=True)
def sha(data):return hashlib.sha256(data).hexdigest()
bank_path=GAME/'BepInEx/plugins/ByzantineCombatAudio/BowShots.dat'
bank=bank_path.read_bytes()
receipt=json.loads((ROOT/'installed.json').read_text(encoding='utf-8-sig'))
assert sha(bank)==receipt['bow']['sha256']
assert sha(Path(receipt['dll']).read_bytes())==receipt['dllSha256']
manifest=json.loads((ROOT/'out/BowShots.json').read_text())
assert sha(bank)==manifest['pack_sha256']
log=(GAME/'BepInEx/LogOutput.log').read_bytes()
OUT.joinpath('LogOutput-observed.log').write_bytes(log)
log_text=log.decode('utf-8-sig',errors='replace')
observed=re.findall(r'Bow releases submitted: (\d+); per-clip counts=([\d,]+)',log_text)
assert observed, 'No game bow-selection observations'
total=int(observed[-1][0]);counts=[int(n) for n in observed[-1][1].split(',')]
assert total==sum(counts) and len(counts) in (4,8) and all(counts)
final_rows=re.findall(r'Bow FINAL dispatch #(\d+):.*?per-clip=([\d,]+); mismatches=(\d+); notDispatched=(\d+)',log_text)
final_observation=None
if final_rows:
    number,values,mismatches,missing=final_rows[-1]
    final_observation=dict(total=int(number),per_clip=[int(n) for n in values.split(',')],
        mismatches=int(mismatches),not_dispatched=int(missing))
    assert final_observation['total']==sum(final_observation['per_clip'])
assert bank[:8]==b'BOWSFX01' and struct.unpack_from('<I',bank,8)[0]==4
offset=12;stats=[];custom=[]
def metrics(samples,rate):
    samples=np.asarray(samples,dtype=np.float64)
    rms=float(np.sqrt(np.mean(samples*samples)))
    return dict(duration_seconds=len(samples)/rate,rms_dbfs=float(20*np.log10(max(rms,1e-12))),
        peak_dbfs=float(20*np.log10(max(np.max(np.abs(samples)),1e-12))))
for i,meta in enumerate(manifest['clips'],1):
    rate,frames,size=struct.unpack_from('<III',bank,offset);offset+=12
    pcm=bank[offset:offset+size];offset+=size
    assert sha(pcm)==meta['pcm_sha256'] and rate==48000 and size==frames*2
    with wave.open(str(OUT/f'CustomBow_{i:02d}.wav'),'wb') as w:
        w.setnchannels(1);w.setsampwidth(2);w.setframerate(rate);w.writeframes(pcm)
    samples=np.frombuffer(pcm,dtype='<i2').astype(np.float64)/32768
    custom.append(samples)
    stats.append(dict(variant=i,pcm_sha256=sha(pcm),source=meta['source'],**metrics(samples,rate)))
assert offset==len(bank) and len({s['pcm_sha256'] for s in stats})==4
correlations=[]
for a in range(4):
    for b in range(a+1,4):
        n=min(len(custom[a]),len(custom[b]));x=custom[a][:n];y=custom[b][:n]
        correlations.append(dict(variants=[a+1,b+1],correlation=float(np.corrcoef(x,y)[0,1])))

# Export the exact stock resources separately for comparison; no gain or audible playback.
sys.path.insert(0,str(ROOT.parents[1]/'.deps/bow-audit'))
import UnityPy
names={'bowtwang 22k','arrowswish1 22k','arrowswish2 22k','arrowshoot1 22k'}
env=UnityPy.load(str(GAME/'Stronghold Crusader Definitive Edition_Data/resources.assets'))
native=[]
for obj in env.objects:
    if obj.type.name!='AudioClip':continue
    clip=obj.read()
    if clip.m_Name not in names:continue
    for filename,audio in clip.samples.items():
        OUT.joinpath('Native_'+filename).write_bytes(audio)
        with wave.open(io.BytesIO(audio),'rb') as w:
            raw=w.readframes(w.getnframes());rate=w.getframerate();channels=w.getnchannels();width=w.getsampwidth()
            assert width==2
            values=np.frombuffer(raw,dtype='<i2').reshape(-1,channels).mean(axis=1)/32768
            native.append(dict(name=clip.m_Name,wav_sha256=sha(audio),**metrics(values,rate)))
assert {n['name'] for n in native}==names
report=dict(observed_at=datetime.now(timezone.utc).isoformat(),observed_plugin_version=receipt['version'],
    observed_dll_sha256=receipt['dllSha256'],bank_sha256=sha(bank),log_sha256=sha(log),
    latest_selection_total=total,selection_counts=counts,custom_clips=stats,pairwise_correlations=correlations,
    native_clips=native,final_observation=final_observation,
    limits='Final observations prove Unity dispatch and expected/actual clip identity, not speaker output or perceived variety. The author reports repetition. Version 0.1.3 restores all four native clips alongside the four custom choices.')
OUT.joinpath('evidence.json').write_text(json.dumps(report,indent=2)+'\n')
OUT.joinpath('EVIDENCE.md').write_text(f'''# Bow audio evidence

Observed game log: **{total} selections**, per recording **{', '.join(map(str,counts))}**.
Latest final Unity dispatch record: **{final_observation}**.
The installed bank matches its receipt and contains four distinct PCM hashes.
The untouched log snapshot, JSON metrics, four installed custom WAVs and four exact
native resource WAVs are in this folder. No audio was played for this audit.

The final observations identify which clips reach Unity. They do not establish
how different those clips sound through the speakers. Version
0.1.2 records the final PlayOneShot clip, expected/actual identity, volume, pan,
PCM fingerprint and per-clip totals, plus selected requests with no final dispatch.
Readback verifies every custom Unity sample against the packed recording.
The author reports repetitive playback despite correct custom clip dispatch.
Version 0.1.3 restores four native choices alongside the four custom recordings.
Acceptance of that mix is pending a new game start and listening.
''',encoding='utf-8')
print(f'PASS: observed {total} selections, counts {counts}; final Unity record {final_observation}; four exact distinct installed PCMs and four native bow resources exported.')
