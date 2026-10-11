"""R152D: stay on the continuous torso below the shoulder/neck opening."""
from pathlib import Path
exec(compile((Path(__file__).resolve().parent/'body_sling_c.py').read_text(),str(Path(__file__).resolve().parent/'body_sling_c.py'),'exec'))
BODY_KNOTS=np.array([[-145,2.015],[-110,2.035],[-75,2.015],[-35,1.935],[0,1.85],[40,1.83],[80,1.84],[120,1.83],[165,1.82],[195,1.82]],float)
