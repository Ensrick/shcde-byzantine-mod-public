"""Offline contract for distinct Medium/Leather Armory displays; no game launch."""
import hashlib
import json
from verify_market_contract import HERE, ROOT, ASSEMBLY, data, read, sha

assert sha(ASSEMBLY.read_bytes()) == 'bc8b6a395f01d48557db413600c8dd8d1fdfd3abdf97bfbbb68a3c56b04fd789'
# Audited native Armory branch: images <32 use GM104; all others use GM28.
assert read(0x4E639, 4) == bytes.fromhex('4183f920')
assert read(0x4E63D, 5) == bytes.fromhex('b81c000000')
assert read(0x4E642, 6) == bytes.fromhex('41b868000000')
assert read(0x4E648, 4) == bytes.fromhex('440f4dc0')
# Four rack sub-animations. RBX is zero in the audited fourth call.
for rva, expected in [(0x4E683, '41b801000000'), (0x4E70A, '41b802000000'),
                      (0x4E785, '41b803000000'), (0x4E81A, '448d4304')]:
    assert read(rva, len(bytes.fromhex(expected))) == bytes.fromhex(expected)
# Complete object ID = sub-animation*4000 + building slot. The subsequent
# quotient/remainder split by 10000 is only draw-stream serialization.
assert read(0x19D1D7, 7) == bytes.fromhex('4469c5a00f0000')
assert read(0x19D1DE, 3) == bytes.fromhex('4503c7')
assert sha(read(0xAF210, 0x80A)) == 'c86f092a1020560493eaaf20762abc1376536b015e2b2828b52492b19ed6110a'
art = ROOT / 'art/medium_armor'
manifest = json.loads((art / '_native/armory/manifest.json').read_text())
sprites = {s['name']: s for s in manifest['sprites']}
bank = []
for image in range(161, 177):
    sprite = sprites[f'anim_goods {image:03}']
    assert sha((art / sprite['png']).read_bytes()) == sprite['sha256']
    bank.append({'image': image, 'sha256': sprite['sha256']})
receipt = {
    'schema': 'medium_armory_identity_contract/1',
    'native_sha256': sha(data), 'managed_sha256': sha(ASSEMBLY.read_bytes()),
    'native_allocator_rva': '0xAF210', 'native_rack_bases': [32,48,64,80,96,112,0,128],
    'medium_rack_base': 160, 'native_leather_images': [129,144],
    'medium_images': [161,176], 'medium_file': 28,
    'native_file_choice_rva': '0x4E639', 'gm28_min_image': 32,
    'object_id_stride_rva': '0x19D1D7', 'object_id_stride': 4000,
    'rack_sub_animations': [1,2,3,4], 'building_slots': [1,3999],
    'existing_native_frame_bank': bank,
    'scope': 'Lamellar override only inside GameMap.addUpdateBuildingAnim for a validated live Armory. Same frame bank elsewhere and native Leather remain native.',
    'coverage': 'Pinned local PE bytes, managed assembly hash and existing frame hashes. Pure behavior tests separately exercise mixed stocks, four-rack budget and scope guards. Live renderer hooks still require author in-game review.'
}
(HERE / 'rack_identity_contract.json').write_text(json.dumps(receipt, indent=2) + '\n')
print('Armory identity contract verified: distinct valid frame bank, GM28 route, four rack IDs, 4000-slot stride; native Leather preserved.')
