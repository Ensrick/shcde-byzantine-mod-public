"""Matched whole-cape comparison of sewn baseline and proposed sewn scene."""
import hashlib, json
from pathlib import Path

recipe = Path(__file__).with_name('render_fabric_proof.py')
reference_digest = hashlib.sha256(recipe.read_bytes()).hexdigest()
exec(compile(recipe.read_text(), str(recipe), 'exec'), globals())
receipt.update(reference_fabric_wrapper_sha256=reference_digest,
               scope='Matched whole-cape proof on actual sewn scene. Rendering only; no saved-source, shader, cloth or motion edits.')
(out / 'receipt.json').write_text(json.dumps(receipt, indent=2))
