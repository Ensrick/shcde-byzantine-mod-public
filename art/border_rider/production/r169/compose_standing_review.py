"""Finite offline atlas review; no Blender, sprite export, install or bank audit."""
import argparse
from collections import OrderedDict
from contextlib import contextmanager
import ctypes
from ctypes import wintypes as wt
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone

import numpy as np
from PIL import Image, ImageDraw, ImageFont, __version__ as PIL_VERSION

OWN = Path(__file__).resolve().parent
REPO = OWN.parents[3]
ACTION = 'standing_aim_3'
BG = (48, 49, 49)
LIMIT = 128 * 1024 * 1024
OFFSETS = (0, 7, 17)


def require(value, reason):
    if not value:
        raise ValueError(reason)


def sha(path):
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def save_new(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2)
        stream.write('\n')


def safe_child(root, name):
    result = (root / name).resolve()
    require(result.is_relative_to(root.resolve()), 'Input path leaves owned source root')
    return result


def physical(path):
    """Resolve a live handle, including compatibility junctions; no file data read."""
    path = Path(path).absolute()
    ancestor = path
    while not ancestor.exists():
        ancestor = ancestor.parent
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, wt.LPVOID, wt.DWORD, wt.DWORD, wt.HANDLE]
    k.CreateFileW.restype = wt.HANDLE
    k.GetFinalPathNameByHandleW.argtypes = [wt.HANDLE, wt.LPWSTR, wt.DWORD, wt.DWORD]
    k.CloseHandle.argtypes = [wt.HANDLE]
    handle = k.CreateFileW(str(ancestor), 0x80, 7, None, 3, 0x02000000, None)
    require(handle != ctypes.c_void_p(-1).value, 'Cannot resolve physical output ancestor')
    try:
        name = ctypes.create_unicode_buffer(32768)
        require(k.GetFinalPathNameByHandleW(handle, name, len(name), 0), 'Cannot read physical output path')
        return dict(ancestor=str(ancestor), physical=name.value, suffix=path.relative_to(ancestor).as_posix())
    finally:
        k.CloseHandle(handle)


def shader_helper():
    folder = REPO / 'runtime/troop-dds-20261012/conversion'
    previous = list(sys.path)
    try:
        sys.path.insert(0, str(folder))
        spec = importlib.util.spec_from_file_location('br_review_cpu_shader', folder / 'quality.py')
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        require(Path(sys.modules['mask_policy'].__file__).resolve() == folder / 'mask_policy.py',
                'Unexpected shader policy module')
        return module
    finally:
        sys.path[:] = previous


def tint(colour, mask, team, helper):
    """Captured shader RGB at cutoff0; beauty alpha, G and baked shadow unchanged."""
    c, m = np.asarray(colour), np.asarray(mask)
    rgb = helper.tinted_rgb(c[:, :, :3].astype(np.float32) / 255.,
                            m[:, :, 0:1].astype(np.float32) / 255., team)
    out = c.copy()
    out[:, :, :3] = np.rint(rgb * 255.).clip(0, 255).astype('uint8')
    return Image.fromarray(out)


class Bank:
    def __init__(self, raw, finished, atlas, phases=64, facings=tuple(range(8))):
        self.raw, self.finished, self.atlas = map(Path, (raw, finished, atlas))
        self.r = json.loads((self.raw / 'frames.json').read_bytes())
        self.m = json.loads((self.finished / 'frames.json').read_bytes())
        self.phases, self.facings = phases, tuple(facings)
        expected = {(p, f) for p in range(phases) for f in facings}
        self.rows = {(x['phase_index'], x['horse_facing']): x for x in self.m['frames']}
        self.anchors = {(x['phase_index'], x['horse_facing']): x['seat_anchor_px'] for x in self.r['frames']}
        require(len(self.rows) == len(self.m['frames']) and len(self.anchors) == len(self.r['frames']) and
                set(self.rows) == expected and set(self.anchors) == expected,
                'Incomplete or duplicate phase/facing coverage')
        require(self.m['complete'] and self.r['complete'], 'Incomplete source receipts')
        require(self.m['action'] == self.r['action'] == ACTION, 'Wrong source action')
        require(self.m['input_sha256'] == self.r['input_sha256'] and self.m['camera'] == self.r['camera'],
                'Source/camera metadata differs')
        require(self.m['raw_receipt_sha256'] == sha(self.raw / 'frames.json'), 'Finished/raw identity mismatch')
        self.size = tuple(self.m['camera']['canvas'])
        self.pivot = tuple(self.m['camera']['pivot_px_top_left'])
        self.manifests, self.frames, self.pages = {}, {}, OrderedDict()
        for layer in ('lower', 'upper'):
            folder = self.atlas / layer
            manifest = json.loads((folder / 'manifest.json').read_bytes())
            require(manifest['action'] == ACTION and manifest['layer'] == layer and
                    manifest['frame_count'] == len(expected), 'Atlas action/layer/count differs')
            require(manifest['input_frames_sha256'] == sha(self.finished / 'frames.json'), 'Atlas/finished identity mismatch')
            require(manifest['frames_tsv_sha256'] == sha(folder / 'frames.tsv'), 'Atlas TSV changed')
            indexed = {x['slot']: x for x in manifest['frames']}
            require(len(indexed) == len(manifest['frames']) == len(expected) and
                    set(indexed) == {p * 8 + f for p, f in expected},
                    'Atlas slots incomplete')
            tsv = [line.split('\t') for line in (folder / 'frames.tsv').read_text().splitlines()]
            require(tsv[0] == ['slot', 'alt', 'page', 'x', 'y', 'w', 'h', 'pivot_x', 'pivot_y', 'ppu'], 'Unexpected TSV schema')
            require(len(tsv) == len(expected) + 1, 'TSV row count differs')
            require({int(cells[0]) for cells in tsv[1:]} == set(indexed), 'TSV slots differ')
            for cells in tsv[1:]:
                slot, alt, page, x, y, width, height = map(int, cells[:7])
                px, py, ppu = map(float, cells[7:])
                frame = indexed[slot]
                page_height = manifest['pages'][page]['size'][1]
                require(alt == 0 and ppu == 64 and [x, page_height-y-height, width, height] ==
                        [frame['x'], frame['y'], frame['w'], frame['h']], 'TSV rectangle/alt/PPU differs')
                require(abs(px * width - frame['pivot_x']) < 1e-6 and abs(py * height - frame['pivot_y']) < 1e-6,
                        'TSV pivot differs')
            self.manifests[layer], self.frames[layer] = manifest, indexed
        self.images = OrderedDict()

    def inventory(self):
        result = {self.raw / 'frames.json': sha(self.raw / 'frames.json'),
                  self.finished / 'frames.json': sha(self.finished / 'frames.json')}
        for key, row in self.rows.items():
            for layer in ('lower', 'upper'):
                for name, digest in [('path', 'sha256'), ('mask', 'mask_sha256')]:
                    item = row['images'][layer]
                    result[safe_child(self.finished, item[name])] = item[digest]
            composite = safe_child(self.finished, row['key'] + '_composite.png')
            result[composite] = sha(composite)
        for layer, m in self.manifests.items():
            folder = self.atlas / layer
            for name in ('manifest.json', 'frames.tsv'):
                result[folder / name] = sha(folder / name)
            for page in m['pages']:
                result[safe_child(folder, page['file'])] = page['sha256']
                result[safe_child(folder, page['mask'])] = page['mask_sha256']
        return {p.relative_to(REPO).as_posix(): digest for p, digest in result.items()}

    def page(self, layer, number, kind):
        key = (layer, number, kind)
        if key not in self.pages:
            info = self.manifests[layer]['pages'][number]
            path = safe_child(self.atlas / layer, info['file' if kind == 'beauty' else 'mask'])
            require(sha(path) == info['sha256' if kind == 'beauty' else 'mask_sha256'], 'Atlas page hash changed')
            with Image.open(path) as image:
                require(tuple(info['size']) == image.size and max(image.size) <= 4096, 'Atlas size differs')
                self.pages[key] = image.convert('RGBA')
            while len(self.pages) > 4:
                self.pages.popitem(last=False)[1].close()
        self.pages.move_to_end(key)
        return self.pages[key]

    def layer(self, phase, facing, layer):
        key = (phase, facing, layer)
        if key not in self.images:
            item = self.rows[(phase, facing)]['images'][layer]
            packed = self.frames[layer][phase * 8 + facing]
            require(packed['source'] == item and packed['export_id'] == self.rows[(phase, facing)]['slot'],
                    'Packed source/export identity differs')
            require(packed['box'] == item['bounds'], 'Packed/source trim differs')
            x, y, width, height = packed['x'], packed['y'], packed['w'], packed['h']
            box = tuple(item['bounds'])
            require([box[2]-box[0], box[3]-box[1]] == [width, height], 'Trim size differs')
            require(abs(self.pivot[0] - packed['pivot_x'] - box[0]) < 1e-6 and
                    abs(self.pivot[1] - (height-packed['pivot_y']) - box[1]) < 1e-6, 'Native pivot placement differs')
            result = []
            for kind, name, digest in [('beauty', 'path', 'sha256'), ('mask', 'mask', 'mask_sha256')]:
                path = safe_child(self.finished, item[name])
                require(sha(path) == item[digest], 'Finished image/mask hash changed')
                with Image.open(path) as original:
                    original = original.convert('RGBA')
                    require(original.size == self.size, 'Finished canvas differs')
                    crop = self.page(layer, packed['page'], kind).crop((x, y, x+width, y+height))
                    require(crop.tobytes() == original.crop(box).tobytes(), 'Atlas crop differs from finished source')
                    restored = Image.new('RGBA', self.size)
                    restored.paste(crop, box[:2])
                    restored_array, original_array = np.asarray(restored), np.asarray(original)
                    require(np.array_equal(restored_array[:, :, 3], original_array[:, :, 3]) and
                            np.array_equal(restored_array[original_array[:, :, 3] > 0],
                                           original_array[original_array[:, :, 3] > 0]),
                            'Visible pixels outside trim or bad native reconstruction')
                    result.append(restored)
            c, m = map(np.asarray, result)
            require(np.array_equal(c[:, :, 3], m[:, :, 3]), 'Mask alpha differs from beauty')
            require(not np.any(m[:, :, 2]) and not np.any(m[c[:, :, 3] == 0]), 'Mask B/transparent channels differ')
            self.images[key] = tuple(result)
            while len(self.images) > 32:
                for image in self.images.popitem(last=False)[1]:
                    image.close()
        self.images.move_to_end(key)
        return self.images[key]

    def shift(self, lower, upper, facing):
        a, b = self.anchors[(lower, facing)], self.anchors[(upper, facing)]
        require(len(a) == len(b) == 2 and all(math.isfinite(v) for v in a+b), 'Nonfinite seat anchor')
        d = (a[0]-b[0], a[1]-b[1])
        require(math.hypot(d[0]-round(d[0]), d[1]-round(d[1])) <= math.sqrt(.5)+1e-6, 'Pivot rounding bound differs')
        return round(d[0]), -round(d[1])

    def layout(self):
        left = top = 0
        right, bottom = self.size
        count = 0
        for facing in self.facings:
            for lower in range(self.phases):
                for upper in range(self.phases):
                    dx, dy = self.shift(lower, upper, facing)
                    box = self.rows[(upper, facing)]['images']['upper']['bounds']
                    left, top = min(left, box[0]+dx), min(top, box[1]+dy)
                    right, bottom = max(right, box[2]+dx), max(bottom, box[3]+dy)
                    count += 1
        pad = [max(0, -left)+4, max(0, -top)+4, max(0, right-self.size[0])+4, max(0, bottom-self.size[1])+4]
        width = self.size[0]+pad[0]+pad[2]
        height = self.size[1]+pad[1]+pad[3]
        return dict(padding=pad, tile=[width+(width%2), height+(height%2)], anchorPairs=count)

    def paired(self, lower, upper, facing, layout, team=None, helper=None):
        lo, lm = self.layer(lower, facing, 'lower')
        up, um = self.layer(upper, facing, 'upper')
        if team is not None:
            lo, up = tint(lo, lm, team, helper), tint(up, um, team, helper)
        dx, dy = self.shift(lower, upper, facing)
        px, py = layout['padding'][:2]
        frame = Image.new('RGBA', tuple(layout['tile']))
        for im, x, y in ((lo, px, py), (up, px+dx, py+dy)):
            box = im.getbbox()
            require(box is None or (box[0]+x >= 0 and box[1]+y >= 0 and
                    box[2]+x <= frame.width and box[3]+y <= frame.height), 'Translated alpha would clip')
            frame.alpha_composite(im, (x, y))
        return frame

    def check_pixels(self, resources=None):
        count = 0
        for phase in range(self.phases):
            for facing in self.facings:
                lo, _ = self.layer(phase, facing, 'lower')
                up, _ = self.layer(phase, facing, 'upper')
                expected = Image.alpha_composite(lo, up)
                with Image.open(self.finished / (self.rows[(phase, facing)]['key'] + '_composite.png')) as composite:
                    require(composite.convert('RGBA').tobytes() == expected.tobytes(), 'Saved synchronized composite differs')
                count += 1
                if resources and count % 16 == 0:
                    resources.check()
        return dict(phaseFacingPairs=count, atlasBeautyMaskCropComparisons=count*4,
                    synchronizedComposites=count, semanticChecked=False)


def playback(path, phases=64):
    source = json.loads(Path(path).read_bytes())
    banks = [b for b in source['banks'] if b['action'] == ACTION]
    require([b['horseOffsetTicks'] for b in banks] == list(OFFSETS), 'Wrong playback offsets')
    for bank in banks:
        require(bank['tick_ms'] == 25 and len(bank['frames']) == 78, 'Wrong native shot clock')
        for index, frame in enumerate(bank['frames']):
            require(frame['tick'] == index and [v['facing'] for v in frame['views']] == list(range(8)), 'Playback direction/tick coverage differs')
            require(all(v['action'] == ACTION and 0 <= v['lower'] < phases and 0 <= v['upper'] < phases
                        for v in frame['views']), 'Playback selects absent phase/action')
    return banks


def grid(bank, views, layout, helper, team='red'):
    width, height = layout['tile']
    sheet = Image.new('RGB', (width*4, (height+24)*2+24), BG)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=14)
    draw.text((6, 4), 'Standing aim3 / existing atlas pixels / SEMANTIC PENDING / author review', fill=(255, 221, 140), font=font)
    for index, view in enumerate(views):
        im = bank.paired(view['lower'], view['upper'], view['facing'], layout, helper.PALETTE[team], helper)
        x, y = index%4*width, index//4*(height+24)+24
        sheet.paste(im, (x, y+24), im)
        draw.text((x+4, y+5), f"F{view['facing']} horse{view['lower']} rider{view['upper']}", fill='white', font=font)
    return sheet


def inventory_matches(inventory):
    for name, digest in inventory.items():
        require(sha(REPO / name) == digest, 'Pinned input changed: ' + name)


def production_bank():
    root = REPO / 'art/border_rider/production/r164/_work'
    return Bank(root/'raw'/ACTION, root/'finished'/ACTION, root/'atlas'/ACTION)


def source_files():
    return [OWN / name for name in ('compose_standing_review.py', 'test_compose_standing_review.py',
                                    'ASSEMBLED_REVIEW_PROPOSAL.json', 'REVIEW_COMPOSER.md')]


def image_library_files():
    roles = {'Pillow.Image': Image.__file__, 'Pillow.ImageDraw': ImageDraw.__file__,
             'Pillow.ImageFont': ImageFont.__file__, 'Pillow.imaging': Image.core.__file__,
             'Pillow.imagingft': importlib.util.find_spec('PIL._imagingft').origin,
             'Pillow.png': importlib.util.find_spec('PIL.PngImagePlugin').origin,
             'numpy': np.__file__, 'numpy.multiarray': np._core._multiarray_umath.__file__}
    return {role: dict(path=str(Path(path).resolve()), sha256=sha(path)) for role, path in roles.items()}


def committed_sources():
    for path in source_files():
        rel = path.relative_to(REPO).as_posix()
        require(subprocess.check_output(['git', 'show', 'HEAD:'+rel], cwd=REPO).replace(b'\r\n', b'\n') ==
                path.read_bytes().replace(b'\r\n', b'\n'), 'Composer source must be committed and unchanged')


def make_plan(destination, evidence, ffmpeg):
    committed_sources()
    destination, evidence, ffmpeg = map(lambda x: Path(x).absolute(), (destination, evidence, ffmpeg))
    require(destination.parent == Path('C:/CodexArtReviews') and destination.name == 'border-r169-standing-aim3-review-1',
            'Only this owned managed review destination is allowed')
    require(not destination.exists() and not evidence.exists(), 'Existing review/evidence must be preserved')
    require(evidence.resolve().is_relative_to((OWN/'_work').resolve()), 'Evidence must stay in owned production work root')
    for path in (destination, evidence):
        require(physical(path)['physical'].startswith('\\\\?\\C:\\'), 'Output/evidence ancestor is not physical C')
    proposal = json.loads((OWN/'ASSEMBLED_REVIEW_PROPOSAL.json').read_bytes())
    require(sha(ffmpeg) == proposal['ffmpegSha256'] and sha(sys.executable) == proposal['pythonSha256'], 'Tool binary differs')
    require(PIL_VERSION == proposal['pillowVersion'] and np.__version__ == proposal['numpyVersion'], 'Image library version differs')
    libraries = image_library_files()
    require({name: row['sha256'] for name, row in libraries.items()} == proposal['imageLibraryHashes'], 'Pinned image library changed')
    inventory_matches(proposal['sourcePins'])
    bank = production_bank()
    require(bank.size == (384, 384) and bank.pivot == (192, 256), 'Unexpected frozen camera')
    inventory = dict(proposal['sourcePins'], **bank.inventory())
    for path in source_files():
        inventory[path.relative_to(REPO).as_posix()] = sha(path)
    helper = shader_helper()
    plan_path = REPO / 'runtime/border-rider-actions/correction_r164/evidence/playback_plan.json'
    banks = playback(plan_path)
    layout = bank.layout()
    source_commit = subprocess.check_output(['git', 'log', '-1', '--format=%H', '--',
        *[p.relative_to(REPO).as_posix() for p in source_files()]], cwd=REPO).decode().strip()
    return dict(schema='border-rider-r169-assembled-review-plan/1', action=ACTION,
                sourceCommit=source_commit,
                destination=str(destination), evidence=str(evidence), ffmpeg=str(ffmpeg), ffmpegSha256=sha(ffmpeg),
                python=sys.executable, pythonSha256=sha(sys.executable), inventory=inventory,
                imageLibraries={'pillow': PIL_VERSION, 'numpy': np.__version__},
                imageLibraryFiles=libraries,
                layout=layout, offsets=list(OFFSETS), movies=3, movieFrames=156, movieDurationMs=3900,
                exhaustiveSheets=8, exhaustivePairs=512, proofSheets=1, decodedStrips=3,
                decodedStripTicks=[0,39,77], maxOutputBytes=LIMIT,
                temp=str(destination/'_tmp'), requiredGiB=.25, cReserveGiB=200,
                physicalDestination=physical(destination), physicalEvidence=physical(evidence),
                physicalTemp=physical(destination/'_tmp'),
                semanticPending=True, fullActionAccepted=False, fullBankComplete=False,
                appearance='Bay/ChiRho only; standing assembly author verdict pending',
                palette={'red': list(helper.PALETTE['red']), 'blue': list(helper.PALETTE['blue'])},
                nativeShaderBoundary='Captured CPU RGB equation at cutoff0; no GPU/gamma/cutaway/live shader proof',
                renderSourceUntouched=True, installed=False)


def allocated_file_bytes(folder):
    """Actual file allocation, excluding directory/MFT overhead, not file lengths."""
    k = ctypes.WinDLL('kernel32', use_last_error=True)
    k.CreateFileW.argtypes = [wt.LPCWSTR, wt.DWORD, wt.DWORD, wt.LPVOID, wt.DWORD, wt.DWORD, wt.HANDLE]
    k.CreateFileW.restype = wt.HANDLE
    k.GetFileInformationByHandleEx.argtypes = [wt.HANDLE, ctypes.c_int, wt.LPVOID, wt.DWORD]
    k.CloseHandle.argtypes = [wt.HANDLE]
    class Standard(ctypes.Structure):
        _fields_ = [('allocated', ctypes.c_longlong), ('length', ctypes.c_longlong),
                    ('links', wt.DWORD), ('delete', ctypes.c_ubyte), ('directory', ctypes.c_ubyte)]
    total = 0
    for path in Path(folder).rglob('*'):
        if not path.is_file():
            continue
        handle = k.CreateFileW(str(path), 0x80, 7, None, 3, 0, None)
        require(handle != ctypes.c_void_p(-1).value, 'Cannot read output allocation')
        try:
            info = Standard()
            require(k.GetFileInformationByHandleEx(handle, 1, ctypes.byref(info), ctypes.sizeof(info)), 'Output allocation query failed')
            total += info.allocated
        finally:
            k.CloseHandle(handle)
    return total


class Resources:
    def __init__(self, destination, started=None):
        self.destination = Path(destination)
        self.started = started or time.monotonic()

    def check(self, minimum_free_gib=2):
        require(time.monotonic()-self.started < 900, 'Finite review exceeded900s')
        require(shutil.disk_usage('C:/').free >= 200*1024**3, 'C200GiB reserve reached')
        class Memory(ctypes.Structure):
            _fields_ = [('length', wt.DWORD), ('load', wt.DWORD)] + [(x, ctypes.c_ulonglong) for x in
                ('total', 'available', 'totalPage', 'availablePage', 'totalVirtual', 'availableVirtual', 'extended')]
        memory = Memory()
        memory.length = ctypes.sizeof(memory)
        require(ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memory)), 'Cannot query free host RAM')
        require(memory.available >= minimum_free_gib*1024**3, 'Host RAM capacity floor reached')
        if self.destination.exists():
            require(allocated_file_bytes(self.destination) <= LIMIT, 'Review allocation exceeds128MiB target')


@contextmanager
def encoder_child(argv, prefix, env, **pipes):
    """One owned CPU encoder/decoder handle, with immutable start/exit evidence."""
    child = subprocess.Popen(argv, env=env, creationflags=0x08000000, **pipes)
    started = dict(argv=argv, pid=child.pid, observedStartUtc=datetime.now(timezone.utc).isoformat())
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetProcessTimes.argtypes = [wt.HANDLE, ctypes.POINTER(wt.FILETIME), ctypes.POINTER(wt.FILETIME),
                                          ctypes.POINTER(wt.FILETIME), ctypes.POINTER(wt.FILETIME)]
        created, exited, system, user = (wt.FILETIME() for _ in range(4))
        require(kernel.GetProcessTimes(int(child._handle), ctypes.byref(created), ctypes.byref(exited),
                ctypes.byref(system), ctypes.byref(user)), 'Cannot record actual owned child creation time')
        started['creationFileTime100ns'] = (created.dwHighDateTime << 32) | created.dwLowDateTime
        save_new(str(prefix)+'.start.json', started)
        yield child
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=5)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait(timeout=5)
        child.wait(timeout=5)
        for stream in (child.stdin, child.stdout, child.stderr):
            if stream:
                stream.close()
        try:
            save_new(str(prefix)+'.exit.json', dict(started, exitCode=child.returncode,
                     observedExitUtc=datetime.now(timezone.utc).isoformat(), handleWaitCompleted=True))
        finally:
            # Close even when evidence publication fails; never claim a missing receipt.
            child._handle.Close()


def encode_movie(ffmpeg, target, frames, size, resources, log, env):
    """Stream one finite movie; preserve failed output, terminate only owned handle."""
    argv = [str(ffmpeg), '-hide_banner', '-loglevel', 'error', '-n', '-f', 'rawvideo', '-pixel_format', 'rgb24',
            '-video_size', f'{size[0]}x{size[1]}', '-framerate', '40', '-i', 'pipe:0', '-an', '-c:v', 'libx264',
            '-preset', 'fast', '-crf', '20', '-threads', '2', '-pix_fmt', 'yuv420p', '-fs', str(5*1024*1024),
            '-movflags', '+faststart', str(target)]
    errors = []
    with Path(log).open('xb') as stderr:
        with encoder_child(argv, log, env, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=stderr) as child:
            def feed():
                try:
                    for frame in frames:
                        require(frame.mode == 'RGB' and frame.size == size, 'Encoder frame geometry changed')
                        child.stdin.write(frame.tobytes())
                except BaseException as error:
                    errors.append(error)
                finally:
                    try:
                        child.stdin.close()
                    except OSError as error:
                        errors.append(error)
            writer = threading.Thread(target=feed, daemon=True)
            writer.start()
            try:
                while child.poll() is None:
                    resources.check()
                    require(Path(log).stat().st_size < 1024*1024, 'Encoder log exceeds bound')
                    require(not errors, 'Frame production/pipe failed')
                    time.sleep(.1)
                writer.join(timeout=5)
                require(not writer.is_alive() and not errors and child.returncode == 0, 'Encoding failed or source incomplete')
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait(timeout=5)
                writer.join(timeout=5)
                require(not writer.is_alive(), 'Owned frame writer did not close')
    return dict(argv=argv, pid=child.pid, exitCode=child.returncode, writerClosed=not writer.is_alive())


def decoded_strip(pixels, size):
    """Contact sheet from three actual decoded RGB frames; no per-frame files."""
    width, height = size
    require(width > 0 and height > 0 and width%2 == height%2 == 0, 'Invalid decoded geometry')
    frame_bytes = width*height*3
    require(len(pixels) == frame_bytes*3, 'Decoded selected-frame count or payload differs')
    sheet = Image.new('RGB', (width//2*3, height//2+48), BG)
    draw = ImageDraw.Draw(sheet)
    draw.text((5,4), 'ACTUAL ENCODED PIXELS / SEMANTIC PENDING / author review', fill=(255,221,140))
    for index, tick in enumerate((0,39,77)):
        frame = Image.frombytes('RGB', size, pixels[index*frame_bytes:(index+1)*frame_bytes])
        # Label the fixed half-size inspection; full-resolution encoded clips remain available.
        sheet.paste(frame.resize((width//2,height//2), Image.Resampling.NEAREST), (index*width//2,48))
        draw.text((index*width//2+4,28), f'Decoded tick{tick} / half size', fill='white')
    return sheet


def decode_movie(ffmpeg, target, size, log, env, resources, strip_path):
    # One sequential decode: all-frame timing hashes plus3 selected RGB frames in RAM.
    selection = r'select=eq(n\,0)+eq(n\,39)+eq(n\,77)'
    argv = [str(ffmpeg), '-v', 'error', '-n', '-threads', '2', '-i', str(target),
            '-map', '0:v:0', '-threads', '2', '-f', 'framemd5', str(log),
            '-map', '0:v:0', '-vf', selection, '-fps_mode', 'passthrough', '-frames:v', '3',
            '-threads', '2', '-pix_fmt', 'rgb24', '-f', 'rawvideo', 'pipe:1']
    captured, failures = [], []
    with encoder_child(argv, log, env, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        def collect():
            try:
                captured.append(child.communicate(timeout=120))
            except BaseException as error:
                failures.append(error)
        reader = threading.Thread(target=collect, daemon=True)
        reader.start()
        try:
            while child.poll() is None:
                resources.check()
                require(not failures, 'Decoder communication failed or timed out')
                require(not Path(log).exists() or Path(log).stat().st_size <= 1024*1024, 'Decode report exceeds bound')
                time.sleep(.1)
            reader.join(timeout=5)
            require(not reader.is_alive() and not failures and len(captured)==1, 'Decoder reader did not complete')
            pixels, errors = captured[0]
            require(len(errors) <= 1024*1024 and child.returncode == 0, 'Movie decode failed')
        finally:
            if child.poll() is None:
                child.terminate()
                try:
                    child.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait(timeout=5)
            reader.join(timeout=5)
            require(not reader.is_alive(), 'Owned decode reader did not close')
    require(Path(log).stat().st_size <= 1024*1024, 'Decode report exceeds bound')
    text = Path(log).read_text(encoding='utf-8')
    rows = [line.split(',') for line in text.splitlines() if line and not line.startswith('#')]
    require(len(rows) == 156 and all(int(x[2]) == i and int(x[3]) == 1 for i, x in enumerate(rows)), 'Decoded movie is truncated or mistimed')
    require('#tb 0: 1/40' in text and f'#dimensions 0: {size[0]}x{size[1]}' in text, 'Decoded dimensions/timebase differ')
    strip = decoded_strip(pixels, size)
    strip.save(strip_path)
    with Image.open(strip_path) as decoded:
        decoded.load()
        require(decoded.tobytes() == strip.tobytes(), 'Decoded contact-sheet roundtrip differs')
    return dict(argv=argv, exitCode=0, frames=156, durationMs=3900, reportSha256=sha(log),
                actualDecodedFilmstripSha256=sha(strip_path), selectedTicks=[0,39,77])


def storage(mode, folder, required=None):
    command = ['powershell.exe', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass', '-File',
               str(REPO.parent/'.storage-maintenance/Invoke-AIStorageMaintenance.ps1'), '-Mode', mode,
               '-ProtectPath', str(folder)]
    if required is not None:
        command += ['-RequiredGiB', str(required)]
    done = subprocess.run(command, capture_output=True, text=True, timeout=120, creationflags=0x08000000)
    require(done.returncode == 0, 'Storage guard refused: '+done.stdout[-1500:]+done.stderr[-500:])
    return dict(argv=command, exitCode=done.returncode, stdout=done.stdout)


def compose(plan):
    destination, evidence = Path(plan['destination']), Path(plan['evidence'])
    require(not destination.exists() and not evidence.exists(), 'Existing result/evidence must be preserved')
    require(plan == make_plan(destination, evidence, plan['ffmpeg']), 'Reviewed plan inputs changed')
    inventory_matches(plan['inventory'])
    lock = REPO/'art/border_rider/production/r165/_work/worker.lock'
    token = ('review-'+str(os.getpid())).encode()
    fd = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(token)
        return compose_locked(plan, lock, token)
    finally:
        if lock.exists() and lock.read_bytes() == token:
            lock.unlink()


def compose_locked(plan, lock, token):
    destination, evidence = Path(plan['destination']), Path(plan['evidence'])
    resources = Resources(destination)
    resources.check(3)
    guard = [storage('Retention', destination), storage('FreeSpace', destination, .25), storage('Check', destination, .25)]
    # No art is created before all source admission and maintained guards pass.
    destination.mkdir()
    evidence.mkdir(parents=True)
    require(physical(destination)['physical'].startswith('\\\\?\\C:\\') and physical(evidence)['physical'].startswith('\\\\?\\C:\\'),
            'Created paths no longer resolve to C')
    temporary = Path(plan['temp'])
    temporary.mkdir()
    require(physical(temporary)['physical'].startswith('\\\\?\\C:\\'), 'TEMP is no longer physical C')
    env = dict(os.environ, TEMP=str(temporary), TMP=str(temporary), OMP_NUM_THREADS='2',
               OPENBLAS_NUM_THREADS='2', MKL_NUM_THREADS='2', DOTNET_ADD_GLOBAL_TOOLS_TO_PATH='false',
               DOTNET_GENERATE_ASPNET_CERTIFICATE='false')
    state = dict(schema='border-rider-r169-review-state/1', state='checking-existing-pixels', semanticPending=True,
                 fullActionAccepted=False, installed=False, processes=[], outputs={})
    try:
        state['storageGuards'] = guard
        save_new(evidence/'REVIEWED_PLAN.json', plan)
        bank, helper = production_bank(), shader_helper()
        state['pixelChecks'] = bank.check_pixels(resources)
        layout = bank.layout()
        require(layout == plan['layout'], 'Display layout changed')
        banks = playback(REPO/'runtime/border-rider-actions/correction_r164/evidence/playback_plan.json')
        for b in banks:
            offset = b['horseOffsetTicks']
            movie = destination/f'standing_aim_3_offset_{offset}.mp4'
            def frames():
                for _ in range(2):
                    for frame in b['frames']:
                        yield grid(bank, frame['views'], layout, helper)
            size = (layout['tile'][0]*4, (layout['tile'][1]+24)*2+24)
            require(sha(plan['ffmpeg']) == plan['ffmpegSha256'], 'Encoder binary changed')
            state['processes'].append(encode_movie(plan['ffmpeg'], movie, frames(), size, resources, evidence/f'encode_{offset}.log', env))
            state['processes'].append(decode_movie(plan['ffmpeg'], movie, size, evidence/f'decode_{offset}.txt',
                                                  env, resources, destination/f'decoded_offset_{offset}.png'))
            resources.check()
        width, height = layout['tile']
        for first in range(0, 64, 8):
            sheet = Image.new('RGB', (width*8, (height+24)*8+24), BG)
            ImageDraw.Draw(sheet).text((6,4), f'Phases{first}-{first+7} / SEMANTIC PENDING / standing assembly author review',
                                       fill=(255,221,140), font=ImageFont.load_default(size=14))
            for p in range(first, first+8):
                for f in range(8):
                    x, y = f*width, (p-first)*(height+24)+24
                    im = bank.paired(p, p, f, layout, helper.PALETTE['red'], helper)
                    sheet.paste(im, (x, y+24), im)
                    ImageDraw.Draw(sheet).text((x+4, y+5), f'Phase{p}/facing{f}', fill='white')
            path = destination/f'phases_{first:02d}_{first+7:02d}.png'
            sheet.save(path)
            with Image.open(path) as decoded:
                decoded.load()
                require(decoded.size == sheet.size and decoded.tobytes() == sheet.tobytes(), 'Phase sheet roundtrip differs')
            resources.check()
        # Fixed four-facing proof, native1x plus nearest-neighbour4x, actual masks/two palettes.
        proof = Image.new('RGB', (width*8, (height+24)*4), BG)
        for row, team in enumerate(('red', 'blue')):
            for col, f in enumerate((0, 2, 4, 6)):
                im = bank.paired(32, 32, f, layout, helper.PALETTE[team], helper)
                proof.paste(im, (col*width, row*2*(height+24)+24), im)
                # Preserve full native frame: 4x detail is a fixed central window, explicitly labelled.
                box = (max(0, width//2-48), max(0, height//2-48), width//2+48, height//2+48)
                detail = im.crop(box).resize((384,384), Image.Resampling.NEAREST)
                proof.paste(detail, ((col+4)*width, row*2*(height+24)+24), detail)
                mask = bank.layer(32, f, 'upper')[1]
                proof.paste(mask.convert('RGB'), (col*width, (row*2+1)*(height+24)+24))
                ImageDraw.Draw(proof).text((col*width+4, row*2*(height+24)+5), f'{team}/F{f}/native1x', fill='white')
                ImageDraw.Draw(proof).text(((col+4)*width+4, row*2*(height+24)+5), 'Fixed96px detail/nearest4x', fill='white')
                ImageDraw.Draw(proof).text((col*width+4, (row*2+1)*(height+24)+5), 'Original upper RG mask', fill='white')
        proof.save(destination/'native_team_mask_proof.png')
        with Image.open(destination/'native_team_mask_proof.png') as decoded:
            decoded.load()
            require(decoded.size == proof.size and decoded.tobytes() == proof.tobytes(), 'Proof-sheet roundtrip differs')
        (destination/'changes.txt').write_text('Existing atlas pixels assembled; no motion/geometry edits.\n'
            'Three8-facing native-counter loops; all512 synchronized pairs shown.\n'
            'Existing lower shadow and continuous R tint retained; cutoff0 CPU preview.\n'
            'Semantic pending; this standing assembly awaits author approval.\n'
            'Full29/319, native shader/game/deployment acceptance remain open.\n', encoding='utf-8')
        inventory_matches(plan['inventory'])
        require(image_library_files() == plan['imageLibraryFiles'], 'Image libraries changed during review')
        require(sha(plan['ffmpeg']) == plan['ffmpegSha256'] and sha(sys.executable) == plan['pythonSha256'], 'Tool binary changed during review')
        require(not any(temporary.iterdir()), 'Unexpected owned temporary output preserved for investigation')
        temporary.rmdir()
        require(lock.read_bytes() == token, 'Source-bank lease changed during review')
        expected_names = {f'standing_aim_3_offset_{offset}.mp4' for offset in OFFSETS}
        expected_names |= {f'decoded_offset_{offset}.png' for offset in OFFSETS}
        expected_names |= {f'phases_{first:02d}_{first+7:02d}.png' for first in range(0, 64, 8)}
        expected_names |= {'native_team_mask_proof.png', 'changes.txt'}
        require({path.name for path in destination.iterdir()} == expected_names, 'Unexpected review outputs or missing deliverable')
        resources.check()
        state['outputs'] = {p.name: dict(sha256=sha(p), bytes=p.stat().st_size) for p in destination.iterdir() if p.is_file()}
        state.update(state='assembled-review-awaiting-visual-and-author-verdict', allocatedFileBytes=allocated_file_bytes(destination),
                     authorApproved=False, actualNativeShaderVerified=False, all512SynchronizedPairsShown=True,
                     sourceIdentityUnchanged=True, fullBankComplete=False, semanticPending=True)
    except BaseException as error:
        state.update(state='stopped-needs-review-partials-preserved', error=type(error).__name__+': '+str(error))
        raise
    finally:
        save_new(evidence/'RESULT.json', state)
        storage('Retention', destination)
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('plan', 'run'))
    parser.add_argument('--plan', required=True, type=Path)
    parser.add_argument('--destination', type=Path)
    parser.add_argument('--evidence', type=Path)
    parser.add_argument('--ffmpeg', type=Path)
    parser.add_argument('--plan-sha256')
    args = parser.parse_args()
    require(not sys.flags.optimize, 'Normal Python assertion mode is required')
    if args.mode == 'plan':
        require(args.destination and args.evidence and args.ffmpeg, 'Explicit destination, evidence and encoder required')
        plan = make_plan(args.destination, args.evidence, args.ffmpeg)
        save_new(args.plan, plan)
        print(json.dumps(dict(planSha256=hashlib.sha256(canonical(plan)).hexdigest(), executed=False)))
    else:
        plan = json.loads(args.plan.read_bytes())
        require(args.plan_sha256 == hashlib.sha256(canonical(plan)).hexdigest(), 'Reviewed plan hash differs')
        print(json.dumps(compose(plan)))


if __name__ == '__main__':
    main()
