"""Prepare the human VA's20 named WAVs without changing source archives/audio.

Offline asset work only. No installer, runtime rewrite, game or audible playback.
"""
from pathlib import Path
import array
import csv
import hashlib
import io
import json
import math
import re
import statistics
import struct
import subprocess
import sys
import wave
import zlib
from concurrent.futures import ThreadPoolExecutor

H = Path(__file__).resolve().parent
ARCHIVE = Path('C:/Users/danjo/Downloads/MamelukRider.rar')
SESSION = Path('C:/Users/danjo/Downloads/Mamluk.rar')
ARCHIVE_HASH = 'bb477766cdfe7d66a7a4150565f82f73ce6f968a55f6a636ea9e7b27aad85a56'
SEVEN = Path('C:/Program Files/7-Zip/7z.exe')
FF = Path('C:/Users/danjo/AppData/Local/Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe')
SCRIPT = H.parent / 'va_pack_20261022/script.json'
MAGIC = b'MMLKVOX1'
KEY_TEXT = 'ByzantineMod/MamelukRiderVoices/v1'
KEY = hashlib.sha256(KEY_TEXT.encode()).digest()
FLAGS = subprocess.CREATE_NO_WINDOW


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def run(args, **kwargs):
    return subprocess.run([str(a) for a in args], capture_output=True,
                          check=True, creationflags=FLAGS, **kwargs)


def keep(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        assert path.read_bytes() == raw, 'Refuse changed existing output: ' + str(path)
    else:
        path.write_bytes(raw)


def pcm(raw):
    with wave.open(io.BytesIO(raw)) as w:
        fmt = (w.getnchannels(), w.getsampwidth(), w.getframerate())
        frames = w.getnframes()
        payload = w.readframes(frames)
    assert fmt == (1, 2, 44100) and frames > 0 and len(payload) == frames * 2
    samples = array.array('h', payload)
    assert sys.byteorder == 'little'
    peak = max(abs(x) for x in samples)
    rms = math.sqrt(sum(x * x for x in samples) / len(samples))
    return frames, payload, {'samplePeakDBFS':20 * math.log10(peak / 32768),
                            'rmsDBFS':20 * math.log10(rms / 32768),
                            'clippedSamples':sum(abs(x) >= 32767 for x in samples)}


def levels(path):
    result = run([FF, '-hide_banner', '-nostdin', '-i', path, '-af',
                  'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json',
                  '-f', 'null', '-'], text=True)
    values = json.loads(re.findall(r'\{[^{}]+\}', result.stderr)[-1])
    row = {'integratedLUFS':float(values['input_i']),
           'truePeakDBTP':float(values['input_tp'])}
    assert all(math.isfinite(v) for v in row.values())
    return row


def crypt(payload, nonce):
    output = bytearray(payload)
    for offset in range(0, len(output), 32):
        block = hashlib.sha256(KEY + nonce + struct.pack('<I', offset // 32)).digest()
        for i in range(min(32, len(output) - offset)):
            output[offset + i] ^= block[i]
    return bytes(output)


def main():
    data = json.loads(SCRIPT.read_text(encoding='utf-8'))
    lines = data['lines']
    assert len(lines) == 20
    inventory_path = Path('C:/Users/danjo/source/repos/ranger-sprite-prototype/output/voice-carrier-audit/native_inventory.json')
    inventory = json.loads(inventory_path.read_text(encoding='utf-8'))
    expected = {r['file'].lower() for r in inventory['carriers']['Horse Archer']['installedFiles']}
    assert {r['native_file'].lower() for r in lines if r['native_file']} == expected
    assert len(expected) == 19 and sum(r['native_file'] is None for r in lines) == 1
    original_archive = ARCHIVE.read_bytes()
    assert sha(original_archive) == ARCHIVE_HASH, 'Source archive changed'
    allowed = {'MameukRider_' + r['id'] + '.wav' for r in lines} | {'MamelukRider_S6.wav'}
    listing = run([SEVEN, 'l', '-slt', ARCHIVE], text=True).stdout
    members = []
    for block in listing.split('----------', 1)[1].strip().split('\n\n'):
        values = dict(line.split(' = ', 1) for line in block.splitlines() if ' = ' in line)
        if 'Path' not in values:
            continue
        name = values['Path']
        assert name in allowed and Path(name).name == name
        assert values['Folder'] == '-' and values['Encrypted'] == '-'
        assert all(not values.get(k, '') for k in ['Symbolic Link', 'Hard Link', 'Copy Link'])
        assert values.get('Alternate Stream') == '-'
        members.append(values)
    assert len(members) == 21 and {r['Path'] for r in members} == allowed
    assert sum(int(r['Size']) for r in members) < 50 * 1024 ** 2
    run([SEVEN, 't', ARCHIVE])
    # Guard the actual small output destination too; no process/global env edits.
    run(['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
         '-File', 'C:/Users/danjo/source/repos/.storage-maintenance/Invoke-AIStorageMaintenance.ps1',
         '-Mode', 'FreeSpace', '-ProtectPath', H, '-RequiredGiB', '0.05'])
    rows = []
    for line in lines:
        source_name = 'MameukRider_' + line['id'] + '.wav'
        raw = run([SEVEN, 'e', '-so', ARCHIVE, source_name]).stdout
        member = next(r for r in members if r['Path'] == source_name)
        assert len(raw) == int(member['Size'])
        assert f'{zlib.crc32(raw):08X}' == member['CRC']
        source = H / 'source_wavs' / source_name
        keep(source, raw)
        frames, payload, measure = pcm(raw)
        assert measure['clippedSamples'] == 0
        rows.append({**line, 'name':'MamelukRider_' + line['id'] + '.wav',
                     'source':str(source), 'sourceSHA256':sha(raw),
                     'sourcePCM_SHA256':sha(payload), 'frames':frames,
                     'seconds':frames / 44100, 'sourceSamples':measure})
    duplicate = run([SEVEN, 'e', '-so', ARCHIVE, 'MamelukRider_S6.wav']).stdout
    assert duplicate == (H / 'source_wavs/MameukRider_S6.wav').read_bytes()
    with ThreadPoolExecutor(max_workers=4) as pool:
        before = list(pool.map(lambda r:levels(r['source']), rows))
    median_before = statistics.median(r['integratedLUFS'] for r in before)
    gain = round(-14 - median_before, 3)
    profile_path = H / 'mastering_profile.json'
    if profile_path.exists():
        profile = json.loads(profile_path.read_text())
        assert profile['sourceArchiveSHA256'] == ARCHIVE_HASH
        assert abs(profile['sourceMedianLUFS'] - median_before) < .001
        assert profile['targetFamilyMedianLUFS'] == -14
        gain = profile['gainDB']
    work = H / '_work'
    work.mkdir(exist_ok=True)
    assert work.resolve().is_relative_to(H.resolve())

    def master(pair):
        row, pre = pair
        target = H / 'masters' / row['name']
        temp = work / row['name']
        assert not temp.exists(), 'Inspect interrupted owned output before resuming'
        filt = (f'aresample=192000,volume={gain:.3f}dB,'
                'alimiter=limit=0.841395142:attack=5:release=50:level=false:latency=true,'
                'aresample=44100')
        run([FF, '-hide_banner', '-loglevel', 'error', '-nostdin', '-n',
             '-i', row['source'], '-af', filt, '-c:a', 'pcm_s16le', temp])
        raw = temp.read_bytes()
        frames, payload, sample = pcm(raw)
        assert frames == row['frames'] and sample['clippedSamples'] == 0
        post = levels(temp)
        assert post['truePeakDBTP'] <= -1.0
        keep(target, raw)
        assert target.read_bytes() == raw and sha(Path(row['source']).read_bytes()) == row['sourceSHA256']
        assert temp.resolve().parent == work.resolve()
        temp.unlink()
        return {**row, 'sourceLoudness':pre, 'master':str(target),
                'masterSHA256':sha(raw), 'masterPCM_SHA256':sha(payload),
                'masterSamples':sample, 'masterLoudness':post}

    with ThreadPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(master, zip(rows, before)))
    median_after = statistics.median(r['masterLoudness']['integratedLUFS'] for r in rows)
    assert -14.6 <= median_after <= -13.5, median_after
    bank = bytearray(MAGIC + struct.pack('<I', len(rows)))
    for row in rows:
        _, payload, _ = pcm(Path(row['master']).read_bytes())
        label = row['name'].encode('ascii')
        nonce = hashlib.sha256(label + payload).digest()[:16]
        encrypted = crypt(payload, nonce)
        bank += struct.pack('<H', len(label)) + label
        bank += struct.pack('<IHI', 44100, 1, row['frames']) + nonce
        bank += struct.pack('<I', len(encrypted)) + encrypted
    destination = H / 'pack/MamelukRiderVoices.dat'
    keep(destination, bytes(bank))
    # Read the actual saved container independently of the writer loop.
    raw = destination.read_bytes()
    assert raw[:8] == MAGIC and struct.unpack_from('<I', raw, 8)[0] == 20
    cursor, decoded = 12, set()
    for _ in range(20):
        length, = struct.unpack_from('<H', raw, cursor)
        cursor += 2
        label = raw[cursor:cursor+length].decode('ascii')
        cursor += length
        rate, channels, frames = struct.unpack_from('<IHI', raw, cursor)
        cursor += 10
        nonce = raw[cursor:cursor+16]
        cursor += 16
        size, = struct.unpack_from('<I', raw, cursor)
        cursor += 4
        assert 0 < size == frames * 2 and cursor + size <= len(raw)
        payload = crypt(raw[cursor:cursor+size], nonce)
        cursor += size
        row = next(r for r in rows if r['name'] == label)
        assert label not in decoded and (rate, channels, frames) == (44100, 1, row['frames'])
        assert sha(payload) == row['masterPCM_SHA256']
        decoded.add(label)
    assert cursor == len(raw) and len(decoded) == 20
    assert ARCHIVE.read_bytes() == original_archive
    receipt = {'schema':'mameluk-human-voices/1', 'date':'2026-10-23',
               'tools':{'ffmpeg':str(FF), 'ffmpegSHA256':sha(FF.read_bytes()),
                        'sevenZip':str(SEVEN), 'sevenZipSHA256':sha(SEVEN.read_bytes())},
               'nativeSlotInventory':str(inventory_path),
               'nativeSlotInventorySHA256':sha(inventory_path.read_bytes()),
               'archive':str(ARCHIVE), 'archiveSHA256':ARCHIVE_HASH,
               'fullSessionArchive':{'path':str(SESSION), 'sha256':sha(SESSION.read_bytes()),
                                     'extracted':False},
               'script':str(SCRIPT), 'scriptSHA256':sha(SCRIPT.read_bytes()),
               'archiveWAVs':21, 'uniqueCues':20, 'nativeSlots':19, 'customRecruitment':1,
               'duplicateS6':'Byte-identical canonical/misspelled source name; packed once',
               'format':'Mono44100Hz PCM16; original frame counts retained',
               'uniformGainDB':gain, 'targetFamilyMedianLUFS':-14,
               'beforeMedianLUFS':median_before, 'afterMedianLUFS':median_after,
               'worstTruePeakDBTP':max(r['masterLoudness']['truePeakDBTP'] for r in rows),
               'clippedSamples':sum(r['masterSamples']['clippedSamples'] for r in rows),
               'edits':'Uniform family gain plus oversampled peak limiting only. No trims, denoising, tempo, pitch or per-clip normalization.',
               'bank':str(destination), 'bankSHA256':sha(raw),
               'bankMagic':MAGIC.decode(), 'bankKeyDerivation':KEY_TEXT,
               'bankLayout':'Existing Byzantine voice container v1; new exact-unit constants need runtime registration',
               'decodedPCMReadbacks':20, 'entries':rows,
               'mappingConfidence':'Actor-supplied filenames; spelling corrected. Recorded words/performance not independently listened to or transcribed.',
               'actorCredit':'Name not supplied in this chat',
               'installed':False, 'runtimeConsumerRegistered':False,
               'audiblePlaybackOrGameLaunch':False}
    (H / 'PREPARATION.json').write_text(json.dumps(receipt, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    destination.with_suffix('.json').write_text(json.dumps({
        'container':destination.name, 'containerSHA256':sha(raw),
        'magic':MAGIC.decode(), 'keyDerivation':KEY_TEXT,
        'clips':20, 'entries':[{'name':r['name'], 'native':r['native_file'],
                                'seconds':r['seconds'], 'sha256':r['masterSHA256']} for r in rows],
        'installed':False, 'runtimeRegistrationPending':True
    }, indent=2)+'\n')
    with (H / 'ClipIndex.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['name','event','english','arabic','native_file','seconds'])
        writer.writeheader()
        for row in rows:writer.writerow({k:row[k] for k in writer.fieldnames})
    print(f'PASS:20 cues; source/archive preserved; median{median_before:.2f}->{median_after:.2f}LUFS; gain{gain:+.3f}dB;20 bank PCM readbacks; NOT INSTALLED')


if __name__ == '__main__':
    main()
