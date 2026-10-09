"""Prepare/rebuild the nine author-supplied failed-order takes, preserving every other clip.

Preparation checks the installed banks against all current WAV masters, stages
every replacement before promotion, and never writes to the game. Rebuild uses
only committed raw replacements and WAV masters; the bank format stays v1.
"""
from __future__ import annotations
import argparse
import array
import hashlib
import importlib.util
import io
import json
import statistics
import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = ROOT / 'art/voices/replacements_20261008'
REGISTRY = HERE / 'manifest.json'
SPEC = importlib.util.spec_from_file_location('roster_mastering', ROOT/'art/voices/master_roster.py')
mastering = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(mastering)
BANKS = (*mastering.FAMILIES,
         ('FireSiphoner','fire_siphoner','Agrenadier','FSIPVOX1',19),
         ('Cataphract','cataphract','Knight','CTPHVOX1',20))
REQUIRED = {'Hoplite_M4.wav','Sentinel_m4.wav','Sentinel_ATKNT.wav','Vanguard_M4.wav',
            'Varangian_m4.wav','BorderRider_M4.wav','Cataphract_m4.wav',
            'IconBearer_M4.wav','FireSiphoner_M4.wav'}
VERSION = '2026.10.08.1'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def installed_path(game, name):
    plugin = 'ByzantinePreview' if name in ('Hoplite','BorderRider') else 'ByzantineUnits'
    path = Path('BepInEx/plugins') / plugin
    if name == 'Hoplite': path /= 'HopliteAudio'
    return game / path / (name+'Voices.dat')

def read_bank(raw, name, magic, expected_count):
    """Independent full-PCM reader; production C# parsers are a separate gate."""
    stream = io.BytesIO(raw)
    if stream.read(8) != magic.encode() or struct.unpack('<I',stream.read(4))[0] != expected_count:
        raise ValueError('Unexpected bank header: '+name)
    key = hashlib.sha256(f'ByzantineMod/{name}Voices/v1'.encode()).digest()
    entries = {}
    for _ in range(expected_count):
        label = stream.read(struct.unpack('<H',stream.read(2))[0]).decode('ascii')
        rate, channels, frames = struct.unpack('<IHI',stream.read(10))
        nonce = stream.read(16)
        length = struct.unpack('<I',stream.read(4))[0]
        payload = bytearray(stream.read(length))
        if label in entries or rate != 44100 or channels != 1 or frames <= 0 or length != frames*2 or len(payload) != length:
            raise ValueError('Invalid/truncated/duplicate entry: '+label)
        for offset in range(0,length,32):
            block=hashlib.sha256(key+nonce+struct.pack('<I',offset//32)).digest()
            for i in range(min(32,length-offset)): payload[offset+i] ^= block[i]
        entries[label] = (frames,bytes(payload))
    if stream.read(1): raise ValueError('Trailing bank bytes: '+name)
    return entries

def prepare(args):
    intake = json.loads((ROOT/'art/voices/VOICE_REPLACEMENTS_2026-10-08.json').read_text(encoding='utf-8'))
    recordings = intake['recordings']
    if {r['target_mp3'].replace('.mp3','.wav') for r in recordings} != REQUIRED or len(recordings) != 9:
        raise ValueError('The authorized nine replacements must be supplied exactly once')
    stage = args.work.resolve()
    stage.mkdir(parents=True,exist_ok=True)
    previous = {}
    baseline_banks = []
    for name,folder,native,magic,count in BANKS:
        source = installed_path(args.game,name)
        raw = source.read_bytes()
        (stage/(name+'Voices.before.dat')).write_bytes(raw)
        decoded=read_bank(raw,name,magic,count)
        paths=sorted((ROOT/'art'/folder/'audio').glob(name+'_*.wav'))
        if len(paths)!=count or set(decoded)!= {p.name for p in paths}:
            raise ValueError('Master/installed inventory mismatch: '+name)
        for p in paths:
            data=p.read_bytes()
            if mastering.pcm(data)!=decoded[p.name]:
                raise ValueError('Installed bank differs from source master: '+p.name)
            previous[p.relative_to(ROOT).as_posix()]=sha(data)
        baseline_banks.append({'name':name,'folder':folder,'native':native,'magic':magic,'clips':count,
                               'beforeSHA256':sha(raw)})
    registry={'schema':'byzantine_voice_replacements/1','version':VERSION,
              'intake':'art/voices/VOICE_REPLACEMENTS_2026-10-08.json',
              'processing':'Each new order take matches the existing family movement-reply median; 192 kHz peak limiter; no silence trim, time stretch or pitch change. All170 other WAVs remain byte-identical.',
              'entries':[],'banks':baseline_banks,'protectedMasters':{k:v for k,v in previous.items() if Path(k).name not in REQUIRED}}
    profiles={}
    writes=[]
    for recording in recordings:
        unit=recording['unit'].replace(' ','')
        family=next(b for b in BANKS if b[0]==unit)
        folder=family[1]
        label=recording['target_mp3'].replace('.mp3','.wav')
        master_path=ROOT/'art'/folder/'audio'/label
        profile_path=master_path.parent/'VoiceMastering.json'
        if profile_path not in profiles:
            profiles[profile_path]=json.loads(profile_path.read_text())
        profile=profiles[profile_path]
        movements=[e['lufs'] for e in profile['entries'] if e['name'].lower() in
                   {f'{unit}_m{i}.wav'.lower() for i in (1,2,3,5)}]
        target=statistics.median(movements)
        source=args.mp3_dir/recording['source_basename']
        if sha(source.read_bytes())!=recording['sha256']:
            raise ValueError('MP3 intake hash changed: '+source.name)
        raw=stage/('raw-'+label)
        subprocess.run([mastering.FF,'-nostdin','-v','error','-y','-i',str(source),
                        '-map','0:a:0','-ac','1','-ar','44100','-c:a','pcm_s16le',str(raw)],check=True)
        if sha(source.read_bytes())!=recording['sha256']: raise ValueError('MP3 changed during decode')
        measured=mastering.measure(raw)
        gain=round(target-measured['lufs'],3)
        final=stage/label
        for _ in range(4):
            if not -12<=gain<=12: raise ValueError('Unsafe new-take gain: '+label)
            result=mastering.process(raw,final,gain)
            if abs(result['lufs']-target)<=0.3: break
            gain=round(gain+target-result['lufs'],3)
        else: raise ValueError('New-take loudness target not reached: '+label)
        result['name']=label
        raw_path=(HERE/'raw'/label).relative_to(ROOT).as_posix()
        final_path=master_path.relative_to(ROOT).as_posix()
        row={'name':label,'unit':unit,'slot':recording['slot'],
             'rawPath':raw_path,'rawWavSHA256':sha(raw.read_bytes()),
             'masterPath':final_path,'masterSHA256':sha(final.read_bytes()),
             'previousMasterSHA256':previous[final_path],
             'sourceBasename':source.name,'sourceMP3SHA256':recording['sha256'],
             'gainDB':gain,'targetLUFS':target,'sourceLUFS':measured['lufs'],
             'frames':result['frames'],'lufs':result['lufs'],'truePeakDBTP':result['truePeakDBTP']}
        registry['entries'].append(row)
        old=next(e for e in profile['entries'] if e['name']==label)
        old.update(result,baselineWavSHA256=row['rawWavSHA256'],replacementBundle=VERSION,
                   replacementGainDB=gain,sourceMP3SHA256=recording['sha256'],
                   sourceDecodedWavSHA256=row['rawWavSHA256'],sourceLUFS=measured['lufs'])
        profile['replacementBundle']=VERSION
        profile['replacementDurationBasis']='Each new raw take retains its own decoded frame count; new recordings replace the old durations.'
        writes.extend([(HERE/'raw'/label,raw.read_bytes()),(master_path,final.read_bytes())])
        print(f'{label}: {result["frames"]/44100:.2f}s; {gain:+.3f}dB -> {result["lufs"]:.2f} LUFS; peak {result["truePeakDBTP"]:.2f}',flush=True)
    # Refuse a concurrent master change. Promotion begins only after all nine pass.
    for relative, expected in previous.items():
        if sha((ROOT/relative).read_bytes())!=expected: raise ValueError('Concurrent master edit: '+relative)
    for p,data in writes:
        p.parent.mkdir(parents=True,exist_ok=True)
        p.write_bytes(data)
    for p,profile in profiles.items():
        profile['afterMedianLUFS']=statistics.median(e['lufs'] for e in profile['entries'])
        profile['maxTruePeakDBTP']=max(e['truePeakDBTP'] for e in profile['entries'])
        p.write_text(json.dumps(profile,indent=2)+'\n',encoding='utf-8')
    REGISTRY.parent.mkdir(parents=True,exist_ok=True)
    REGISTRY.write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    rebuild()
    verify(args.game,baseline=True)

def rebuild():
    registry=json.loads(REGISTRY.read_text(encoding='utf-8'))
    mastering.OUT.mkdir(parents=True,exist_ok=True)
    for name,folder,native,magic,count in BANKS:
        paths=sorted((ROOT/'art'/folder/'audio').glob(name+'_*.wav'))
        if len(paths)!=count: raise ValueError('Wrong canonical master count: '+name)
        mastering.write_bank(name,native,magic,paths,0)
        manifest_path=mastering.OUT/(name+'Voices.json')
        manifest=json.loads(manifest_path.read_text())
        manifest.pop('additionalGainDB',None)
        manifest['voiceBundleVersion']=VERSION
        manifest['replacementClips']=[r['name'] for r in registry['entries'] if r['unit']==name]
        manifest['masteringPolicy']='Existing mastered WAVs preserved; replacement gain/loudness in the pinned replacement manifest.'
        manifest_path.write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    verify()

def verify(game=None,baseline=False):
    registry=json.loads(REGISTRY.read_text(encoding='utf-8'))
    expected={r['masterPath']:r['masterSHA256'] for r in registry['entries']}
    expected.update(registry['protectedMasters'])
    if len(expected)!=179: raise ValueError('Expected full179 master inventory')
    for relative,digest in expected.items():
        if sha((ROOT/relative).read_bytes())!=digest: raise ValueError('Master hash differs: '+relative)
    total=changed=0
    for name,folder,_,magic,count in BANKS:
        path=installed_path(game,name) if game and not baseline else mastering.OUT/(name+'Voices.dat')
        decoded=read_bank(path.read_bytes(),name,magic,count)
        masters=ROOT/'art'/folder/'audio'
        if set(decoded)!= {p.name for p in masters.glob(name+'_*.wav')}: raise ValueError('Bank inventory differs')
        for label,pcm in decoded.items():
            if pcm!=mastering.pcm((masters/label).read_bytes()): raise ValueError('PCM/master mismatch: '+label)
        if baseline:
            old=read_bank(installed_path(game,name).read_bytes(),name,magic,count)
            delta={label for label in decoded if decoded[label]!=old[label]}
            want={r['name'] for r in registry['entries'] if r['unit']==name}
            if delta!=want: raise ValueError('Unexpected changed clip set: '+name)
            changed+=len(delta)
        total+=count
    if baseline and changed!=9: raise ValueError('Expected exactly nine changes')
    with tempfile.TemporaryDirectory(prefix='voice-replacement-reproduction-') as tmp:
        for row in registry['entries']:
            raw=(ROOT/row['rawPath']).read_bytes()
            final=(ROOT/row['masterPath']).read_bytes()
            if sha(raw)!=row['rawWavSHA256'] or mastering.pcm(raw)[0]!=mastering.pcm(final)[0]: raise ValueError('Raw replacement/duration differs')
            samples=array.array('h',mastering.pcm(final)[1])
            if any(abs(x)>=32767 for x in samples): raise ValueError('Clipped replacement samples')
            reproduced=Path(tmp)/row['name']
            levels=mastering.process(ROOT/row['rawPath'],reproduced,row['gainDB'])
            if sha(reproduced.read_bytes())!=row['masterSHA256']:
                raise ValueError('Pinned source/gain does not reproduce the master: '+row['name'])
            if abs(levels['lufs']-row['targetLUFS'])>0.3:
                raise ValueError('Replacement command-family loudness differs: '+row['name'])
    print(f'PASS: full {total} PCM/master matches; protected170 SHA-256 matches; nine raw durations/clipping checks'+('; exactly9 changed versus installed baseline' if baseline else ''),flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('mode',choices=('prepare','rebuild','verify'))
    p.add_argument('--mp3-dir',type=Path,default=Path.home()/'Downloads')
    p.add_argument('--game',type=Path)
    p.add_argument('--work',type=Path,default=ROOT/'_work/voice-intake-20261008/replacement-stage')
    p.add_argument('--baseline',action='store_true')
    args=p.parse_args()
    if args.mode=='prepare':
        if not args.game: p.error('prepare requires --game (read-only baseline)')
        prepare(args)
    elif args.mode=='rebuild': rebuild()
    else: verify(args.game,args.baseline)

if __name__=='__main__': main()
