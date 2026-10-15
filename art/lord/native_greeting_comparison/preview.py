"""Read original Lord sprites and native greeting tables; create offline reference videos.

Firefly pixels stay in the explicitly selected private output directory, never Git.
No game launch, installed file write, Blender, retarget or motion synthesis.
"""
import argparse
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import time

from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO.parent / 'ranger-sprite-prototype/.deps'))
LORDS = (('Crusader', 'body_lord'), ('Arabian', 'body_saladin'), ('Bedouin', 'body_bedouin_lord'))
EXPECTED_ASSET = '9567ebdce10ef16baf12cf49a9cbdfa064d6b159cdbf3b2d180ea6d04c79730a'
DLL_SHA = 'fbcb93195fc7efca9bdac5204852efdd76f9818f59a6711750d77c9cef2831e2'
TABLES = ((0x333830, 62), (0x3338C0, 100), (0x333940, 100), (0x3339C0, 126), (0x333AC0, 100))
SIZE = 192
PIVOT = (96, 144)
BG = (53, 55, 62)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda: f.read(4 * 1024 * 1024), b''): h.update(block)
    return h.hexdigest()


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + '\n', encoding='utf-8')


def free_ram():
    class Mem(ctypes.Structure):
        _fields_ = [('length', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ('total', 'available', 'page', 'pagefree', 'virtual', 'virtualfree', 'ext')]
    m = Mem(); m.length = ctypes.sizeof(m)
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.available / 2**30


def native_tables(path):
    assert sha(path) == DLL_SHA, 'Installed native DLL differs from the measured table baseline'
    raw = path.read_bytes(); pe = struct.unpack_from('<I', raw, 0x3C)[0]
    count = struct.unpack_from('<H', raw, pe + 6)[0]; opt = struct.unpack_from('<H', raw, pe + 20)[0]
    sections = []
    for i in range(count):
        size, rva, disk_size, disk = struct.unpack_from('<IIII', raw, pe + 24 + opt + 40*i + 8)
        sections.append((rva, max(size, disk_size), disk))
    result = []
    for index, (rva, length) in enumerate(TABLES):
        base, size, disk = next(s for s in sections if s[0] <= rva < s[0] + s[1])
        offset = disk + rva - base; order = []
        for value in struct.unpack_from('<1024b', raw, offset):
            if value <= 0: break
            order.append(value)
        assert len(order) == length and all(1 <= p <= 48 for p in order)
        result.append(dict(variant=index+1, rva=hex(rva), order=order, entries=length,
                           seconds=length/10, updates_per_entry=4, nominal_updates_per_second=40))
    return result


def extract(a):
    import UnityPy
    assert not (a.out/'EXTRACTED.json').exists(), 'Existing extraction is immutable'
    assert not a.out.resolve().is_relative_to(REPO), 'Native pixel output must be outside Git'
    a.out.mkdir(parents=True, exist_ok=True)
    assert shutil.disk_usage(a.out).free > 150 * 1024**2
    tables = native_tables(a.game_data/'Plugins/x86_64/CrusaderDE.dll')
    asset = a.game_data/'resources.assets'; asset_hash = sha(asset)
    # The longer digest is the original baseline, also recorded by the Lord survey.
    assert asset_hash == EXPECTED_ASSET, asset_hash
    deadline = time.monotonic()+600
    while free_ram() < 4.0:
        if time.monotonic() >= deadline: raise RuntimeError('Waiting for 4GiB RAM expired; no asset load')
        print('Waiting for memory; other jobs remain running', flush=True); time.sleep(15)
    env = UnityPy.load(str(asset)); matcher = re.compile(r'(body_lord|body_saladin|body_bedouin_lord)-(\d+)$')
    selected = {}; records = []
    for obj in env.objects:
        if obj.type.name != 'Sprite': continue
        match = matcher.fullmatch(obj.peek_name())
        if not match: continue
        slot = int(match[2])
        if not 256 <= slot < 640: continue
        selected[(match[1], slot)] = obj
    assert len(selected) == 3*48*8, len(selected)
    folder = a.out/'sprites'; folder.mkdir(exist_ok=False)
    for label, body in LORDS:
        for slot in range(256, 640):
            obj = selected[(body, slot)]; sprite = obj.read(); image = sprite.image.convert('RGBA')
            width, height = image.size; px = round(sprite.m_Pivot.x*width); py = round(sprite.m_Pivot.y*height)
            x = PIVOT[0]-px; y = PIVOT[1]-(height-py)
            assert x >= 0 and y >= 0 and x+width <= SIZE and y+height <= SIZE, (body, slot, image.size, x, y)
            canvas = Image.new('RGBA', (SIZE, SIZE)); canvas.alpha_composite(image, (x, y))
            output = folder/f'{body}-{slot}.png'; canvas.save(output)
            records.append(dict(body=body, slot=slot, phase=(slot-256)//8+1, facing=slot%8,
                                path_id=obj.path_id, rect=[width,height], sprite_pivot=[px,py],
                                sha256=sha(output), file=output.name))
        print('Extracted original '+label+' greeting sprites', flush=True)
    assert sha(asset)==asset_hash and sha(a.game_data/'Plugins/x86_64/CrusaderDE.dll')==DLL_SHA
    write(a.out/'EXTRACTED.json',dict(asset_sha256=asset_hash, native_dll_sha256=DLL_SHA,
          tables=tables, sprite_records=records, count=len(records), native_scale_unchanged=True,
          pivot=PIVOT, canvas=[SIZE,SIZE], generator_sha256=sha(__file__), asset_and_game_writes=0,
          timing_scope='Native tables at nominal40Hz; not a live game capture. No x greeting sprites.'))
    sheet = Image.new('RGB', (SIZE*8, (SIZE+28)*3), BG); d = ImageDraw.Draw(sheet)
    for row,(label,body) in enumerate(LORDS):
        for facing in range(8):
            image=Image.open(folder/f'{body}-{256+facing}.png');sheet.paste(image,(SIZE*facing,(SIZE+28)*row),image)
            d.text((SIZE*facing+5,(SIZE+28)*row+SIZE+4),f'{label} / facing{facing}',fill='white')
    sheet.save(a.out/'all_facings_phase1.png')
    print('EXTRACTION_COMPLETE', flush=True)


def package(a):
    data=json.loads((a.out/'EXTRACTED.json').read_text());folder=a.out/'sprites'
    assert len(data['sprite_records'])==1152 and len(set(a.facings))==len(a.facings)
    assert all(0<=f<8 for f in a.facings)
    ff=Path(os.environ['LOCALAPPDATA'])/'Programs/Python/Python313/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg-win-x86_64-v7.1.exe'
    probe=Path(os.environ['LOCALAPPDATA'])/'Programs/youtube-dl-gui/resources/app.asar.unpacked/binaries/ffprobe.exe'
    assert ff.is_file() and probe.is_file()
    font=lambda n:ImageFont.truetype('C:/Windows/Fonts/arial.ttf',n)
    images={}
    for r in data['sprite_records']:
        path=folder/r['file'];assert sha(path)==r['sha256']
        if r['facing'] in a.facings:
            with Image.open(path) as im: images[(r['body'],r['phase'],r['facing'])]=im.resize((SIZE*2,SIZE*2),Image.Resampling.NEAREST)
    width=SIZE*6; height=112+len(a.facings)*(SIZE*2+28)
    output=a.out/'Native_Lord_Greetings.mp4';assert not output.exists()
    cmd=[str(ff),'-hide_banner','-loglevel','error','-nostdin','-n','-f','rawvideo','-pix_fmt','rgb24','-s',f'{width}x{height}',
         '-r','10','-i','pipe:0','-an','-c:v','libx264','-threads','2','-preset','fast','-crf','17','-pix_fmt','yuv420p','-r','30',
         '-color_range','tv','-colorspace','bt709','-movflags','+faststart',str(output)]
    shown=[]
    with (a.out/'ENCODE.log').open('wb') as log:
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=log,stderr=log,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        for table in data['tables']:
            for index,phase in enumerate(table['order']):
                frame=Image.new('RGB',(width,height),BG);d=ImageDraw.Draw(frame)
                d.text((14,8),'ORIGINAL LORD GREETINGS | nominal game timing',font=font(23),fill=(244,238,220))
                d.text((14,38),f'Greeting {table["variant"]}/5  |  {table["seconds"]:.1f}s  |  pose {phase}/48  |  2x nearest-neighbour',font=font(18),fill=(204,205,209))
                for column,(label,body) in enumerate(LORDS):
                    d.text((column*SIZE*2+12,76),label+' Lord',font=font(24),fill='white')
                    for row,facing in enumerate(a.facings):
                        y=112+row*(SIZE*2+28);d.text((column*SIZE*2+12,y+3),f'Facing {facing}',font=font(16),fill=(198,200,206))
                        frame.paste(images[(body,phase,facing)],(column*SIZE*2,y+28),images[(body,phase,facing)])
                proc.stdin.write(frame.tobytes())
                shown.append(dict(variant=table['variant'],entry=index,phase=phase))
                if index in (0,len(table['order'])//2,len(table['order'])-1):
                    frame.save(a.out/f'greeting_{table["variant"]}_entry_{index:03d}.png')
            print('Packaged native greeting '+str(table['variant']),flush=True)
        proc.stdin.close();assert proc.wait(timeout=120)==0,'Encoder failed; see ENCODE.log'
    meta=json.loads(subprocess.check_output([str(probe),'-v','error','-select_streams','v:0','-count_frames',
                    '-show_entries','stream=width,height,r_frame_rate,nb_read_frames,duration','-of','json',str(output)],creationflags=subprocess.CREATE_NO_WINDOW))
    stream=meta['streams'][0];assert int(stream['nb_read_frames'])==len(shown)*3
    assert stream['r_frame_rate']=='30/1' and abs(float(stream['duration'])-48.8)<.001
    write(a.out/'PREVIEW.json',dict(movie=str(output),movie_sha256=sha(output),probe=meta,facings=a.facings,
          native_entries=shown,entry_seconds=.1,entry_count=len(shown),duration=48.8,
          source_receipt_sha256=sha(a.out/'EXTRACTED.json'),recipe_sha256=sha(__file__),ffmpeg_sha256=sha(ff),
          no_interpolation_or_retiming=True,scaling='All units share2x nearest-neighbour and the exact original ground pivot',
          scope='Original installed sprite pixels, shared native greeting orders. Nominal native cadence, not captured gameplay or runtime palette proof.'))
    print(json.dumps(dict(movie=str(output),sha256=sha(output),seconds=48.8)),flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=('extract','package'))
    p.add_argument('--game-data',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    p.add_argument('--facings',type=int,nargs='+',default=[3,1]);a=p.parse_args()
    (extract if a.mode=='extract' else package)(a)
