"""Export the installed custom spear strike bank into an author listening folder."""
import argparse
import csv
import hashlib
import io
import json
import struct
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GAME = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
LABELS = ['Recording 1', 'Recording 2 - Take A', 'Recording 2 - Take B', 'Recording 3', 'Recording 4 - Take A', 'Recording 4 - Take B']

def save(path, data):
    if path.exists() and path.read_bytes() != data:
        raise ValueError(f'Existing review file differs; preserving it: {path}')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)

def export(downloads, output):
    installed = GAME/'BepInEx/plugins/ByzantinePreview/SpearAudio/SpearImpacts.dat'
    manifest = json.loads((ROOT/'runtime/preview/out/audio/SpearImpacts.json').read_text())
    pack = installed.read_bytes()
    assert hashlib.sha256(pack).hexdigest() == manifest['pack_sha256']
    assert pack[:8] == b'SPRSFX01' and struct.unpack_from('<I', pack, 8)[0] == len(manifest['clips']) == 16
    sources = list(dict.fromkeys(row['source'] for row in manifest['clips']))
    assert len(sources) == len(LABELS)
    labels = dict(zip(sources, LABELS)); per_source = {}; rows = []; offset = 12
    for number, metadata in enumerate(manifest['clips'], 1):
        rate, frames, length = struct.unpack_from('<III', pack, offset); offset += 12
        pcm = pack[offset:offset+length]; offset += length
        assert length == frames*2 and hashlib.sha256(pcm).hexdigest() == metadata['pcm_sha256']
        source = metadata['source']; per_source[source] = per_source.get(source, 0) + 1
        filename = f'{number:02d} - {labels[source]} - Strike {per_source[source]}.wav'
        wav = io.BytesIO()
        with wave.open(wav, 'wb') as stream:
            stream.setnchannels(1); stream.setsampwidth(2); stream.setframerate(rate); stream.writeframes(pcm)
        target = output/'Strike Clips'/filename; save(target, wav.getvalue())
        with wave.open(str(target), 'rb') as stream:
            assert stream.readframes(stream.getnframes()) == pcm
        rows.append([number, filename, source, *metadata['crop_seconds'], round(frames/rate, 3)])
    assert offset == len(pack)
    for number, source in enumerate(sources, 1):
        raw = (downloads/source).read_bytes()
        expected = next(m['source_sha256'] for m in manifest['clips'] if m['source'] == source)
        assert hashlib.sha256(raw).hexdigest() == expected, source
        save(output/'Original Recordings'/f'{number:02d} - {labels[source]}.wav', raw)
    table = io.StringIO(newline=''); writer = csv.writer(table)
    writer.writerow(['Clip number', 'Strike filename', 'Original source filename', 'Crop start seconds', 'Crop end seconds', 'Duration seconds'])
    writer.writerows(rows); save(output/'Clip Index.csv', table.getvalue().encode('utf-8-sig'))
    save(output/'README.txt', (
        'SPEAR STRIKE SOUND REVIEW\r\n\r\n'
        'Strike Clips contains the 16 individual custom impacts currently installed in the game.\r\n'
        'Each numbered WAV contains the exact installed PCM, with no new processing.\r\n'
        'Original Recordings contains copies of your six complete source recordings.\r\n'
        'Clip Index.csv records the source and crop times for each strike.\r\n\r\n'
        'To remove any strike from the game pool, tell me its two-digit clip number or filename.\r\n'
        'Deleting a review copy does not change the installed game bank.\r\n'
        'These are the custom contact strikes; native spear/chop kill cues are a separate bank.\r\n'
    ).encode('utf-8'))
    save(output/'Review Manifest.json', (json.dumps({'installed_bank_sha256':manifest['pack_sha256'],
        'clips':manifest['clips'], 'exported_clip_files':[row[1] for row in rows], 'exact_installed_pcm':True}, indent=2)+'\n').encode())
    print(f'Exported and verified 16 exact installed strike WAVs and six original recordings: {output}')

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--downloads', type=Path, default=Path.home()/'Downloads')
    parser.add_argument('--output', type=Path, default=Path.home()/'Downloads/Spear Strike Sounds')
    args = parser.parse_args(); export(args.downloads, args.output)
