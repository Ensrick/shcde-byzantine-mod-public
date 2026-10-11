"""Route the body sling below the moving left upper arm, like a rifle sling."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_l.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_l.py'),'exec'))
BODY_KNOTS=np.array([[-25,1.935],[0,1.85],[40,1.69],[80,1.58],[120,1.57],[165,1.55],[195,1.54]],float)
