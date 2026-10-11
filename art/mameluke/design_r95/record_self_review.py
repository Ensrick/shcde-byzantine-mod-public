"""Record actual authoring-agent image inspection only after explicit confirmation."""
from pathlib import Path
import argparse, hashlib, json, re
H=Path(__file__).resolve().parent
parser=argparse.ArgumentParser()
parser.add_argument('--all-17-sheets-opened',action='store_true',required=True)
args=parser.parse_args()
def read(name):return json.loads((H/name).read_text())
def sha(p):
    with Path(p).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()
S,R,P,M,B=map(read,['scene_receipt.json','render_receipt.json','proof_receipt.json','media_receipt.json','proof_media_receipt.json'])
assert sha(S['scene'])==S['scene_sha256']==R['scene_sha256']==P['scene_sha256']
assert sha(S['source_scene'])==S['source_sha256']
sheets=[r for r in M['outputs'] if 'pixels' in r]+B['outputs'];assert len(sheets)==17
native=[]
for row in R['images']+P['images']:
    assert sha(row['path'])==row['sha256']
    if 'view' in row:
        finish=S['registry'][row['key']]['palette']['name'] if 'name' in S['registry'][row['key']]['palette'] else row['key'].rsplit('_',1)[0]
        sheet=Path(S['scene']).parent/'review_dark'/(row['key'].rsplit('_',1)[0]+'_'+row['view']+'_gold_silver.jpg')
    elif row['name'].startswith(('before_','after_')):
        sheet=Path(S['scene']).parent/'proof_review'/(row['name'].split('_',1)[1]+'_before_after.jpg')
    else:sheet=Path(S['scene']).parent/'review_dark/extra_proof_finishes.jpg'
    assert sheet.exists()
    native.append(dict(row,root_visually_reviewed_in_composed_sheet=str(sheet),native_opened_separately=False))
assert len(native)==31
for row in sheets:assert sha(row['path'])==row['sha256']
page=Path(S['scene']).parent/'review_dark/index.html';text=page.read_text()
assert 'OPTIONS' not in text and 'METADATA' not in text and text.count('<option value=')==10
links=[]
for ref in re.findall(r'(?:src|href)="([^"]+)"',text):
    if not ref.startswith(('http:','https:','#')):
        path=page.parent/ref;assert path.is_file(),path;links.append(str(path))
for key in S['registry']:
    for view in ['mounted','upper']:assert (page.parent/'../native_palettes'/f'{key}_{view}.png').is_file()
dest=H/'review_receipt.json';assert not dest.exists()
dest.write_text(json.dumps(dict(scene_sha256=S['scene_sha256'],source_sha256=S['source_sha256'],
    reviewer='authoring agent, self-review',independent_review=False,
    all31_native_images_visually_reviewed_via_composed_sheets=True,native_images=native,
    all17_comparison_sheets_opened=True,comparison_sheets=sheets,
    gallery_html_and_all_static_dynamic_local_links_checked=True,gallery_links=links,browser_interaction_tested=False,
    observations=[
      'Matched ruddy proof visibly changes former pale purple/silver cast to a deeper copper-red finish on rider scale plates and horse head/neck/front/rear barding.',
      'Blue-grey is cool steel, ruddy is red-brown, charcoal is dark steel. Warm and muted brass are close subdued tones; brass is somewhat lighter/yellower. Both trim sets remain distinguishable.',
      'Source engraved wear, plate relief and nonmetal leather remain visible; red cloth/wrap, accepted head/neck silhouette and gear are stable.',
      'Shield becomes more upright in matched front/quarter views. Front/side show retained arm/fist and center grip; no new visible gross collision is apparent in this static pose.',
      'All complete mounted views keep the entire horse, hooves and helmet tip in frame. Close-ups intentionally show the upper model.',
    ],viewing_limits='Native PNGs decoded/hash checked and visually inspected via labelled JPEG alpha-composites. Pair sheets have native-size panels; the tools downscaled tall grids and the three-image extra proof for display. No claim of exact JPEG pixel equivalence or independent review.',
    remaining=['Author color/shield verdict','Motion on new scale carrier and all-action clearances','Full team/horse/loadout and mounted bow banks','Sprite export','Game integration and QA'],
    author_review='pending',installed=False),indent=2))
print('Recorded actual self-review of31 native frames through17 sheets; author approval pending.')
