"""Prepare the seven supplied sword/wooden-shield contacts; preserve original WAVs."""
import argparse
import hashlib
import json
import math
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = (
    'blades_striking_wood_#1-1791077622521.wav',
    'blades_striking_wood_#1-1791077639412.wav',
    'blades_striking_wood_#2-1791077618699.wav',
    'blades_striking_wood_#2-1791077642939.wav',
    'blades_striking_wood_#3-1791077616071.wav',
    'blades_striking_wood_#3-1791077646261.wav',
    'blades_striking_wood_#4-1791077626079.wav',
)
RATE = 48000

def build(downloads, output):
    crops = []
    for name in SOURCES:
        path = downloads / name
        with wave.open(str(path), 'rb') as w:
            assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 2, 2)
            mono = [(l+r)/2 for l,r in struct.iter_unpack('<hh', w.readframes(w.getnframes()))]
        window = 240
        energy = [math.sqrt(sum(v*v for v in mono[i:i+window])/len(mono[i:i+window]))
                  for i in range(0,len(mono),window)]
        peak_energy = max(energy)
        loud = [i for i,e in enumerate(energy) if e >= peak_energy*.1]
        groups = [[loud[0]]]
        for i in loud[1:]:
            if i-groups[-1][-1] > 16: groups.append([])
            groups[-1].append(i)
        assert len(groups) == 1, f'Unexpected multiple strikes: {name}'
        start = max(0,loud[0]*window-240)
        end = min(len(mono),(loud[-1]+1)*window+2400)
        samples = mono[start:end]
        active = [v for i in loud for v in mono[i*window:(i+1)*window]]
        rms = math.sqrt(sum(v*v for v in active)/len(active))
        crops.append((samples,rms,max(abs(v) for v in samples),dict(
            source=name,source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            crop_seconds=[start/RATE,end/RATE],detected_strikes=1)))
    ceiling = 20675
    target = min(32768*10**(-18/20), *(rms*ceiling/peak for _,rms,peak,_ in crops))
    clips = []
    for samples,rms,peak,meta in crops:
        gain = target/rms
        values = [round(v*gain*max(0,min(1,i/48,(len(samples)-1-i)/480))) for i,v in enumerate(samples)]
        pcm = struct.pack('<'+'h'*len(values),*values)
        assert values[0] == values[-1] == 0 and max(abs(v) for v in values) <= ceiling
        meta.update(rate=RATE,channels=1,samples=len(values),gain=gain,
            active_rms_target_dbfs=20*math.log10(target/32768),
            peak_dbfs=20*math.log10(max(abs(v) for v in values)/32768),
            pcm_sha256=hashlib.sha256(pcm).hexdigest())
        clips.append((pcm,meta))
    assert len({m['pcm_sha256'] for _,m in clips}) == len(SOURCES)
    bank = bytearray(b'SHLDSFX1'+struct.pack('<I',len(clips)))
    for pcm,m in clips: bank.extend(struct.pack('<III',RATE,m['samples'],len(pcm))+pcm)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_bytes(bank)
    output.with_suffix('.json').write_text(json.dumps(dict(pack_sha256=hashlib.sha256(bank).hexdigest(),
        pack_size=len(bank),source_note='Author-supplied Downloads WAVs; local use; redistribution rights not recorded.',
        clips=[m for _,m in clips]),indent=2)+'\n',encoding='utf-8')
    for i,(pcm,m) in enumerate(clips,1):
        with wave.open(str(output.with_name(f'ShieldHit_{i:02d}.wav')),'wb') as w:
            w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(pcm)
    print('Built seven distinct single-strike contacts:', ', '.join(f"{m['samples']/RATE:.3f}s" for _,m in clips))

if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--downloads',type=Path,default=Path.home()/'Downloads')
    p.add_argument('--output',type=Path,default=ROOT/'runtime/combat-audio/out/ShieldHits.dat')
    a = p.parse_args();build(a.downloads,a.output)
