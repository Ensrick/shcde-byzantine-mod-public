"""Complete test-only CATV1 banks; never unit artwork or an installable export.

The tiny fixture contains every required native track, part and slot. The hybrid
shares the sixteen unchanged tracks by hardlink and replaces only lance_walk:
its phase96 contains the original640 retained packets; other slots stay tiny.
No sparse files, missing banks, source mutation or full corpus duplication.
"""
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import struct
import zlib

ROOT = Path(__file__).resolve().parents[4]
OWNED_ROOT = ROOT/'_work'
LIMIT = 128 * 2**20
MANIFEST_LIMIT = 2 * 2**20
ACTIONS = (
    ('mace_walk',128),('lance_walk',128),('mace_canter',128),('lance_canter',128),
    ('mace_rest',72),('lance_rest',72),('mace_rare_rest',72),('lance_rare_rest',72),
    ('medium_lance',50),('downward_lance',50),('mace_melee',36),
    ('mace_cheer',90),('lance_cheer',90),('mace_death',97),('mace_arrow_death',97),
    ('lance_death',97),('lance_arrow_death',97))
YELLOW = (1,3,4,5,6,9,12,13,14,17,19,20,21,22)
COATS = ('Bay','Black','IronGrey','Chestnut','Palomino','White')
STYLES = ('lamellar','scale')
SHAPES = ('almond_kite','sentinel_round','long_kite')


def need(value, message):
    if not value:
        raise ValueError(message)


def part_keys():
    parts = [f'core_{style}_{finish}{owner}' for style in STYLES
             for finish in ('steel','fire_gilded') for owner in ('','_black')]
    parts += ['horse_'+coat for coat in COATS]
    for shield in range(23):
        key = f'shield_{shield:02d}'
        parts += [key,key+'_black']
        if shield in YELLOW:
            parts.append(key+'_yellow')
    parts += [f'shadow_{style}_{shape}' for style in STYLES for shape in SHAPES]
    need(len(parts) == len(set(parts)) == 80, 'Exact80 part domain required')
    return tuple(parts)


def action_catalog(hybrid=False):
    result = []
    for action, phases in ACTIONS:
        fps = 40 if 'walk' in action or 'canter' in action else 20
        duration = (phases-1 if 'death' in action else phases)/fps
        large = hybrid and action == 'lance_walk'
        result.append(dict(action=action,phases=phases,duration=duration,
            width=384 if large else 32,height=384 if large else 32,
            pivotX=192 if large else 16,groundY=240 if large else 16))
    return tuple(result)


def _deflate(raw):
    codec = zlib.compressobj(6,zlib.DEFLATED,-15)
    return codec.compress(raw)+codec.flush()


def tiny_layer():
    # Valid scene-linear premultiplied half RGB .5/.25/.125, alpha1/team.5,
    # and a finite30metre depth. This is synthetic test data, not soldier art.
    raw = struct.pack('<6H',0x3800,0x3400,0x3000,0x3c00,0x3800,30000)
    return struct.pack('<4s6H',b'CLY1',1,1,4,4,2,0)+_deflate(raw)


def zero_shadow(size):
    need(type(size) is int and size in (32,384),'Only two bounded fixture canvases supported')
    return struct.pack('<4s2H',b'CSH1',size,size)+_deflate(bytes(size*size))


def _unique(pairs):
    value = {}
    for key,item in pairs:
        need(key not in value,'Duplicate manifest property')
        value[key] = item
    return value


def _pin(path):
    path = Path(path)
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(2**20),b''):
            digest.update(block)
    return dict(path=str(path.resolve()),bytes=path.stat().st_size,sha256=digest.hexdigest())


def validate_roots(tiny_root, hybrid_root, *, owned_root=OWNED_ROOT):
    tiny,hybrid,owned = (Path(p).resolve() for p in (tiny_root,hybrid_root,owned_root))
    need(tiny.drive.casefold() == hybrid.drive.casefold() == 'c:', 'Fixture writes must stay on C:')
    need(tiny != hybrid and tiny.parent == hybrid.parent,'Fresh sibling fixture roots required')
    need(tiny.is_relative_to(owned) and hybrid.is_relative_to(owned)
         and tiny != owned and hybrid != owned,'Fixture roots must stay in the owned workspace')
    need(not tiny.exists() and not hybrid.exists(),'Preserve existing fixtures; roots must be fresh')
    need(tiny.parent.is_dir(),'Owned fixture parent must already exist')
    return tiny,hybrid


def _manifest(path, *, with_pin=False):
    path = Path(path).resolve()
    need(path.is_file() and 0 < path.stat().st_size <= MANIFEST_LIMIT,'Bounded retained manifest required')
    with path.open('rb') as stream:
        raw = stream.read(MANIFEST_LIMIT+1)
    need(0 < len(raw) <= MANIFEST_LIMIT,'Bounded retained manifest bytes required')
    parsed_pin = dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
    value = json.loads(raw.decode('utf-8-sig'),object_pairs_hook=_unique)
    need(value['schema'] == 'cat-low-memory-packets/1' and value['synthetic'] is False,
         'Actual retained packet manifest required')
    scenarios = value['scenarios']
    need(len(scenarios) == 1 and scenarios[0] == dict(action='lance_walk',phases=[96],width=384,height=384,groundY=240),
         'Exactly original lance_walk phase96/canvas required')
    source = Path(value['directory']).resolve()
    need(Path(value['directory']).is_absolute() and source.is_dir(),'Absolute retained source directory required')
    rows = {}
    paths = set()
    for row in value['packets']:
        need(row['action'] == 'lance_walk' and row['phase'] == 96,'Packet action/phase differs')
        face,part = row['face'],row['part']
        need(type(face) is int and 0 <= face < 8 and part in part_keys(),'Packet part/facing differs')
        need(type(row['bytes']) is int and 8 <= row['bytes'] <= 64*2**20
             and re.fullmatch('[0-9a-f]{64}',row['sha256']),'Bounded source packet identity required')
        need(not Path(row['file']).is_absolute(),'Relative retained packet path required')
        packet = (source/row['file']).resolve()
        need(packet.is_relative_to(source) and packet != source,'Packet path escapes retained root')
        identity = (part,face)
        need(identity not in rows and str(packet).casefold() not in paths,'Packet identities or files alias')
        paths.add(str(packet).casefold())
        rows[identity] = dict(path=str(packet),bytes=row['bytes'],sha256=row['sha256'])
    need(len(rows) == 640 and set(rows) == {(part,face) for part in part_keys() for face in range(8)},
         'Complete640 original packet domain required')
    result = (path,source,rows)
    return (*result,parsed_pin) if with_pin else result


def _round_up(size, allocation):
    return (size+allocation-1)//allocation*allocation


def estimate_layout(rows, allocation=4096):
    """Conservative new unique-file allocation, including metadata headroom."""
    need(type(allocation) is int and allocation > 0,'Positive native allocation unit required')
    need(set(rows) == {(p,f) for p in part_keys() for f in range(8)},'Complete source lengths required')
    colour,small_shadow,large_shadow = tiny_layer(),zero_shadow(32),zero_shadow(384)
    tiny = hybrid_new = 0
    for action,phases in ACTIONS:
        count = phases*8
        index = 8+count*44
        for part in part_keys():
            tiny_packet = small_shadow if part.startswith('shadow_') else colour
            tiny += _round_up(count*len(tiny_packet),allocation)+_round_up(index,allocation)
            if action == 'lance_walk':
                packet = large_shadow if part.startswith('shadow_') else colour
                data = (count-8)*len(packet)+sum(rows[part,face]['bytes'] for face in range(8))
                hybrid_new += _round_up(data,allocation)+_round_up(index,allocation)
    # Two catalogs, hash files, explicit fixture labels and directory/MFT/build
    # contingency. These are estimates; final unique-file allocation is measured.
    metadata = 2*2**20
    contingency = 8*2**20
    total = tiny+hybrid_new+metadata+contingency
    return dict(tiny_bank_allocated_bytes=tiny,hybrid_new_bank_allocated_bytes=hybrid_new,
        metadata_reserve_bytes=metadata,contingency_bytes=contingency,
        estimated_peak_new_allocation_bytes=total,allocation_unit_bytes=allocation,limit_bytes=LIMIT)


def _allocation_unit(path):
    need(os.name == 'nt','Actual Windows allocation measurement required')
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetDiskFreeSpaceW.argtypes = [wintypes.LPCWSTR,*([ctypes.POINTER(wintypes.DWORD)]*4)]
    kernel.GetDiskFreeSpaceW.restype = wintypes.BOOL
    sectors,sector_bytes,free,total = (wintypes.DWORD() for _ in range(4))
    if not kernel.GetDiskFreeSpaceW(str(Path(path).anchor),ctypes.byref(sectors),ctypes.byref(sector_bytes),ctypes.byref(free),ctypes.byref(total)):
        raise ctypes.WinError(ctypes.get_last_error())
    result = sectors.value*sector_bytes.value
    need(result > 0,'Native allocation unit unavailable')
    return result


def _allocated(path, allocation):
    kernel = ctypes.WinDLL('kernel32',use_last_error=True)
    kernel.GetCompressedFileSizeW.argtypes = [wintypes.LPCWSTR,ctypes.POINTER(wintypes.DWORD)]
    kernel.GetCompressedFileSizeW.restype = wintypes.DWORD
    high = wintypes.DWORD()
    ctypes.set_last_error(0)
    low = kernel.GetCompressedFileSizeW(str(path),ctypes.byref(high))
    if low == 0xffffffff and ctypes.get_last_error():
        raise ctypes.WinError(ctypes.get_last_error())
    return _round_up(low+(high.value<<32),allocation)


def allocated_unique(roots, allocation):
    seen = set();total = logical = paths = 0
    for root in roots:
        for path in Path(root).rglob('*'):
            info = path.stat(follow_symlinks=False)
            need(not stat.S_ISLNK(info.st_mode) and not getattr(info,'st_file_attributes',0)&0x400,
                 'Generated fixture tree contains a reparse point')
            if not stat.S_ISREG(info.st_mode):
                continue
            need(not getattr(info,'st_file_attributes',0)&0x200,'Sparse fixture files are forbidden')
            need(info.st_ino != 0,'Reliable native file identity required for hardlink allocation accounting')
            paths += 1
            key = (info.st_dev,info.st_ino)
            if key in seen:
                continue
            seen.add(key);logical += info.st_size;total += _allocated(path,allocation)
    return dict(file_paths=paths,unique_files=len(seen),unique_logical_bytes=logical,
        unique_allocated_file_bytes=total,allocation_unit_bytes=allocation,
        hardlink_paths_deduplicated=paths-len(seen),directory_metadata_included=False)


def _verified_source_pins(manifest, rows):
    result = [_pin(manifest)]
    for identity,row in sorted(rows.items()):
        actual = _pin(row['path'])
        need(actual == row,'Retained source packet changed: '+str(identity))
        with Path(row['path']).open('rb') as stream:
            header = stream.read(16)
        if identity[0].startswith('shadow_'):
            need(len(header) >= 8 and struct.unpack('<4s2H',header[:8]) == (b'CSH1',384,384),
                 'Original source shadow canvas differs')
        else:
            need(len(header) == 16,'Original source CLY header missing')
            magic,w,h,x,y,scale,flags = struct.unpack('<4s6H',header)
            need(magic == b'CLY1' and scale == 2 and flags == 0 and 0 < w <= 2048 and 0 < h <= 2048
                 and w*h <= 1048576 and x+w <= 768 and y+h <= 768,'Original source CLY bounds differ')
        result.append(actual)
    return result


def _write_bank(directory, part, count, packet, replacements=None):
    replacements = replacements or {}
    path = directory/(part+'.bin');index_path = directory/(part+'.bin.idx')
    digest = hashlib.sha256();index = bytearray(struct.pack('<4sI',b'CIX1',count));offset = 0
    packet_sha = hashlib.sha256(packet).digest()
    with path.open('xb') as target:
        for slot in range(count):
            source = replacements.get(slot)
            if source is None:
                target.write(packet);digest.update(packet);length=len(packet);packet_digest=packet_sha
            else:
                length=0;actual=hashlib.sha256()
                with Path(source['path']).open('rb') as stream:
                    for block in iter(lambda:stream.read(2**20),b''):
                        length += len(block);need(length <= source['bytes'],'Retained source packet grew')
                        actual.update(block);target.write(block);digest.update(block)
                need(length == source['bytes'] and actual.hexdigest() == source['sha256'],'Retained source changed while copying')
                packet_digest=actual.digest()
            index.extend(struct.pack('<qI',offset,length));index.extend(packet_digest);offset += length
    with index_path.open('xb') as target:
        target.write(index)
    data_pin,index_pin = _pin(path),_pin(index_path)
    need(data_pin['bytes'] == offset and data_pin['sha256'] == digest.hexdigest(),'Generated data readback failed')
    need(index_pin['bytes'] == 8+count*44 and index_pin['sha256'] == hashlib.sha256(index).hexdigest(),
         'Generated index readback failed')
    return dict(part=part,data_bytes=offset,data_sha256=data_pin['sha256'],index_bytes=len(index),index_sha256=index_pin['sha256'])


def _catalog(root, actions, banks, label, source_manifest=None):
    lines = ['CATV1']
    for action in actions:
        name = action['action']
        lines.append('\t'.join(map(str,['A',name,action['phases'],format(action['duration'],'.10g'),
            action['width'],action['height'],action['pivotX'],action['groundY']])))
        for part in part_keys():
            row = banks[name,part]
            lines.append('\t'.join(map(str,['B',name,part,row['data_bytes'],row['data_sha256'],row['index_bytes'],row['index_sha256']])))
    raw = ('\n'.join(lines)+'\n').encode();digest = hashlib.sha256(raw).hexdigest()
    with (root/'catalog.tsv').open('xb') as stream:
        stream.write(raw)
    with (root/'catalog.sha256').open('x',encoding='ascii') as stream:
        stream.write(digest+'\n')
    marker = dict(schema='cat-cache-test-fixture/1',classification=label,
        native_format_complete=True,actions=17,banks=1360,phases=1504,slots_per_part=12032,
        total_packets=962560,actual_art_complete=False,installable=False,
        source_manifest=source_manifest,actual_source_phase=96 if source_manifest else None,
        actual_source_packets=640 if source_manifest else 0,
        warning='Synthetic test banks. Not production unit artwork or a CLOSED export.')
    with (root/'FIXTURE.json').open('x',encoding='utf-8') as stream:
        json.dump(marker,stream,indent=2);stream.write('\n')
    return dict(root=str(root),classification=label,catalog_sha256=digest,marker=_pin(root/'FIXTURE.json'),
        actions=17,banks=1360,physical_data_and_index_paths=2720,actual_source_packets=marker['actual_source_packets'])


def _verify_tree(root):
    expected = {'catalog.tsv','catalog.sha256','FIXTURE.json'}
    expected.update(f'{action}/{part}{suffix}' for action,_ in ACTIONS for part in part_keys() for suffix in ('.bin','.bin.idx'))
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}
    need(actual == expected,'Generated fixture file domain differs')


def build(tiny_root, hybrid_root, manifest_path):
    """Write both fresh complete fixtures after all bounds/source checks pass."""
    tiny,hybrid = validate_roots(tiny_root,hybrid_root)
    manifest,source,rows,parsed_pin = _manifest(manifest_path,with_pin=True)
    need(all(not source.is_relative_to(p) and not p.is_relative_to(source)
             and not manifest.is_relative_to(p) for p in (tiny,hybrid)),'Source/output roots overlap')
    allocation = _allocation_unit(tiny)
    estimate = estimate_layout(rows,allocation)
    need(estimate['estimated_peak_new_allocation_bytes'] <= LIMIT,'Fixture estimate exceeds128MiB; reduce output')
    need(shutil.disk_usage(tiny.parent).free >= 100*2**30+estimate['estimated_peak_new_allocation_bytes'],
         'C:100GiB reserve plus conservative fixture allocation unavailable')
    before = _verified_source_pins(manifest,rows)
    need(before[0] == parsed_pin,'Manifest changed since bounded parse; preserve source before creating fixtures')
    tiny.mkdir();hybrid.mkdir()
    banks={};hybrid_banks={};colour=tiny_layer();small=zero_shadow(32);large=zero_shadow(384)
    for action,phases in ACTIONS:
        folder=tiny/action;folder.mkdir();other=hybrid/action;other.mkdir()
        for part in part_keys():
            packet=small if part.startswith('shadow_') else colour
            row=_write_bank(folder,part,phases*8,packet);banks[action,part]=row
            if action != 'lance_walk':
                for suffix in ('.bin','.bin.idx'):
                    original=folder/(part+suffix);linked=other/(part+suffix)
                    os.link(original,linked)
                    need(os.path.samefile(original,linked),'Unchanged fixture bank is not a verified hardlink')
                hybrid_banks[action,part]=row
            else:
                replacements={96*8+face:rows[part,face] for face in range(8)}
                packet=large if part.startswith('shadow_') else colour
                hybrid_banks[action,part]=_write_bank(other,part,phases*8,packet,replacements)
    tiny_info=_catalog(tiny,action_catalog(),banks,'SYNTHETIC_COMPLETE_TINY_CATV1')
    hybrid_info=_catalog(hybrid,action_catalog(True),hybrid_banks,'HYBRID_COMPLETE_TEST_CATV1',parsed_pin)
    _verify_tree(tiny);_verify_tree(hybrid)
    after = _verified_source_pins(manifest,rows)
    need(after[0] == parsed_pin,'Manifest changed since bounded parse')
    need(before == after,'Retained source input bookend changed')
    measured = allocated_unique((tiny,hybrid),allocation)
    need(measured['unique_allocated_file_bytes'] <= LIMIT,'Generated fixture allocation exceeds128MiB')
    return dict(schema='cat-shared-cache-fixture-build/1',complete=True,synthetic=True,installable=False,
        tiny=tiny_info,hybrid=hybrid_info,estimate=estimate,allocation=measured,
        source_before=before,source_after=after,source_unchanged=True,
        hardlinked_unchanged_actions=16,rewritten_hybrid_actions=['lance_walk'],actual_hybrid_packets=640)
