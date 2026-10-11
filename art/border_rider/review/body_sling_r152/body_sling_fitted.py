"""Smooth, bounded equipment clearance around the shoulder and left padding."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_l.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_l.py'),'exec'))
_protected_fit=fit
def fit(bottom,axis,rot,off,objects,world,shapes):
 p,f,rp,rf,info=_protected_fit(bottom,axis,rot,off,objects,world,shapes);rows=p.reshape(-1,6,3)
 for i,row in enumerate(rows):
  # Shoulder band stays above padding rather than cutting across its corner.
  shoulder=float(np.exp(-((i-112)/40.)**4));side=float(np.exp(-((i-380)/35.)**4))
  rows[i]+=rot@np.array([-.012*shoulder+.003*side,0,.030*shoulder])
 info['bounded_band_clearance_recipe']='30mm over right shoulder; 3mm left sleeve, smooth spatial windows; endpoints unchanged'
 return rows.reshape(-1,3),f,rp,rf,info
