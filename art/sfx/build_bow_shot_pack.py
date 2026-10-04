"""Prepare all four author-supplied bow releases for local game use; originals stay untouched."""
import argparse
import hashlib
import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ('Bows_firing_#2-1790481297332.wav', 'Bows_firing_#4-1790481295165.wav',
           'Bows_firing_arrows_#1-1790481311203.wav', 'Bows_firing_arrows_#4-1790481318589.wav')
RATE = 48000

def build(downloads, output):
    crops = []
    for name in SOURCES:
        path = downloads/name
        with wave.open(str(path), 'rb') as source:
            assert (source.getframerate(), source.getnchannels(), source.getsampwidth()) == (RATE, 2, 2)
            mono = [(l+r)/2 for l,r in struct.iter_unpack('<hh', source.readframes(source.getnframes()))]
        window = 96
        energy = [math.sqrt(sum(v*v for v in mono[i:i+window])/len(mono[i:i+window]))
                  for i in range(0, len(mono), window)]
        loud = max(energy)
        onset = next(i*window for i,value in enumerate(energy) if value >= loud*.20)
        end = max(i*window+window for i,value in enumerate(energy) if value >= loud*.015)
        start = max(0, onset-144); end = min(len(mono), end+1200)
        samples = mono[start:end]
        active = [v for i in range(0,len(samples),window)
                  if math.sqrt(sum(x*x for x in samples[i:i+window])/len(samples[i:i+window])) >= loud*.05
                  for v in samples[i:i+window]]
        rms = math.sqrt(sum(v*v for v in active)/len(active)); peak = max(abs(v) for v in samples)
        crops.append((samples, rms, peak, dict(source=name, source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            crop_seconds=[start/RATE,end/RATE], source_onset_seconds=onset/RATE)))
    # One common active RMS target, reduced if necessary so no variant breaches -4 dBFS.
    ceiling = 20675
    target = min(32768*10**(-18/20), *(rms*ceiling/peak for _,rms,peak,_ in crops))
    clips=[]
    for samples,rms,peak,meta in crops:
        gain=target/rms; values=[]
        for i,v in enumerate(samples):
            fade=max(0,min(1,i/48,(len(samples)-1-i)/480))
            values.append(round(v*gain*fade))
        pcm=struct.pack('<'+'h'*len(values),*values)
        assert values[0] == values[-1] == 0 and max(abs(v) for v in values) <= ceiling
        meta.update(rate=RATE,channels=1,samples=len(values),gain=gain,active_rms_target_dbfs=20*math.log10(target/32768),
            peak_dbfs=20*math.log10(max(abs(v) for v in values)/32768),pcm_sha256=hashlib.sha256(pcm).hexdigest())
        clips.append((pcm,meta))
    assert len({m['pcm_sha256'] for _,m in clips})==4
    pack=bytearray(b'BOWSFX01'+struct.pack('<I',len(clips)))
    for pcm,meta in clips:pack.extend(struct.pack('<III',RATE,meta['samples'],len(pcm))+pcm)
    output.parent.mkdir(parents=True,exist_ok=True);output.write_bytes(pack)
    manifest=dict(pack_sha256=hashlib.sha256(pack).hexdigest(),pack_size=len(pack),
        source_note='Author-supplied Downloads WAVs; local QA assets; redistribution rights not recorded.',clips=[m for _,m in clips])
    output.with_suffix('.json').write_text(json.dumps(manifest,indent=2)+'\n',encoding='utf-8')
    for index,(pcm,meta) in enumerate(clips,1):
        with wave.open(str(output.with_name(f'BowShot_{index:02d}.wav')),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(pcm)
    durations = ', '.join(f"{meta['samples']/RATE:.3f}s" for _,meta in clips)
    print(f'Built four distinct bow releases: {output}; durations {durations}')

if __name__ == '__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--downloads',type=Path,default=Path.home()/'Downloads')
    parser.add_argument('--output',type=Path,default=ROOT/'runtime/combat-audio/out/BowShots.dat')
    args=parser.parse_args();build(args.downloads,args.output)
