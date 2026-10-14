"""Read actual Cataphract atlas footprint and routing inputs; never game writes."""
from pathlib import Path
import hashlib, json

H = Path(__file__).resolve().parent; R = H.parents[3]
game = Path('C:/Program Files (x86)/Steam/steamapps/common/Stronghold Crusader Definitive Edition')
root = game / 'BepInEx/plugins/ByzantineUnits'
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
rows, unique_masks = [], {}
for manifest in sorted((root / 'units/Cataphract').rglob('manifest.json')):
    data = json.loads(manifest.read_text(encoding='utf8'))
    colour, masks = 0, 0
    for page in data['pages']:
        pixels = int(page['width']) * int(page['height'])
        colour += pixels * 4; masks += pixels * 4
        for name, expected in [(page['name'], page['sha256']), (page['mask'], page['maskSha256'])]:
            p = manifest.parent / name
            assert sha(p).lower() == expected.lower(), str(p)
        unique_masks[page['maskSha256'].lower()] = pixels * 4
    rows.append({'relative_folder': manifest.parent.relative_to(root).as_posix(),
                 'manifest_sha256': sha(manifest), 'normal': data['normal'], 'alternate': data['alternate'],
                 'pages': len(data['pages']), 'colour_rgba_bytes': colour, 'mask_rgba_bytes': masks})
assert rows
base = next(x for x in rows if x['relative_folder'] == 'units/Cataphract/body_knight')
normal = 23 * 6 * 2 * 2
black = normal
yellow = 14 * 6 * 2 * 2
record = {
    'date': '2026-10-14', 'scope': 'Read-only actual installed Cataphract atlas/managed source inventory; not installed-feature or GPU allocation evidence',
    'installed_assembly_sha256': sha(root / 'ByzantineUnits.dll'), 'atlases': rows,
    'rgba_footprint_if_all_current_atlases_loaded_bytes': sum(x['colour_rgba_bytes'] + x['mask_rgba_bytes'] for x in rows),
    'unique_current_mask_rgba_bytes': sum(unique_masks.values()),
    'unit_art_loader_source': 'runtime/units/src/UnitArt.cs', 'unit_art_loader_source_sha256': sha(R / 'runtime/units/src/UnitArt.cs'),
    'loader_observation': 'Current source eagerly creates RGBA32 pages, with CPU copy released after Unity LoadImage. These dimensions are payload arithmetic, not measured live VRAM residency.',
    'full_appearance_projection': {
        'normal_banks': normal, 'Black_banks': black, 'Yellow_gold_art_banks': yellow,
        'weapon_families': 'Two already reside within each Knight bank; do not double-count them again',
        'estimated_rgba_bytes_at_existing_native_bank_density': (normal + black + yellow) * (base['colour_rgba_bytes'] + base['mask_rgba_bytes']),
        'limits': 'Dense full-source actions would increase this count. File compression and CPU non-readable textures do not reduce RGBA GPU page dimensions.'},
    'required_before_full_variant_promotion': 'Bounded variant/action loading or verified shared component rendering. No eager Cartesian-product atlas load. Keep exact identity, current-owner bank choice and approved 3D material output; verify actual memory/startup/frame behavior in game.'
}
out = H / 'installed_art_audit.json'; assert not out.exists()
out.write_text(json.dumps(record, indent=2) + '\n', encoding='utf8')
print('Read-back verified', len(rows), 'installed Cataphract atlas sets;', round((base['colour_rgba_bytes'] + base['mask_rgba_bytes']) / 2**20), 'MiB per base bank')
