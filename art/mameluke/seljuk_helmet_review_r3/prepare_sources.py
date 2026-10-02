"""Copy/extract only the downloaded Seljuk helmet into private review storage."""
from pathlib import Path
import hashlib,json,zipfile
HERE=Path(__file__).resolve().parent
src=Path.home()/'Downloads/seljuk-helmet-eagle.zip';root=HERE/'_source';root.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(src) as z:
    for i in z.infolist():
        if not (root/i.filename).resolve().is_relative_to(root.resolve()):raise ValueError(i.filename)
    z.extractall(root)
r={'id':'H14','download':str(src),'sha256':hashlib.sha256(src.read_bytes()).hexdigest(),'root':str(root),'models':[str(root/'helmet.fbx')],
   'source_page':'https://www.cgtrader.com/free-3d-models/military/armor/seljuk-helmet-eagle','creator':'bilaleraslan','license':'CGTrader Royalty Free License (no AI)',
   'alternate_creator_page':'https://sketchfab.com/3d-models/seljuk-helmet-eagle-fefbd18a70da49d0bb020350d8084f0b'}
(HERE/'inventory.json').write_text(json.dumps(r,indent=2),encoding='utf-8');print('Seljuk source extracted; original zip retained.')
