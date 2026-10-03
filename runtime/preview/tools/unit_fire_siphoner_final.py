"""Final Fire Siphoner art on native carrier slots; private banks are a separate integration step.

Never edits the blend. Every owner uses the same source time, including the
plume, dropped siphon, embedded arrow and blood. Inactive deaths stay hidden.
The old unit_fire_siphoner adapter stays available for the old prototype.
"""
from pathlib import Path
import json,sys,math
try:
 import bpy
 from mathutils import Matrix
except ImportError:bpy=None
REPO=Path(__file__).resolve().parents[3];FOLDER=REPO/'art/fire_siphoner/finish_r1'
BLEND=FOLDER/'fire_siphoner_final_art_r1.blend';UNIT='FireSiphoner';FILE='body_arab_grenadier';MAX_SLOT=1255
INPUTS=('art/fire_siphoner/finish_r1/fire_siphoner_final_art_r1.blend','art/fire_siphoner/finish_r1/final_receipt.json','art/fire_siphoner/finish_r1/finish_common.py')
SHADOW_EXCLUDE=('FS_Finish_Death_arrow_blood','FS_Finish_Death_forward_blood','FS_Death_','Fire_Siphoner_Death_Blood')
BLOCKS=['walk','melee','aim','idle','death_arrow','death_back','death_forward']
DEATHS={'death_arrow':('arrow',672),'death_back':('forward',864),'death_forward':('forward',1056)}
def frames(block):
 if block=='walk':return [(p,f,a,8*p+f) for p in range(16) for a in (False,True) for f in range(8)]
 if block in ('melee','aim'):return [(p,f,False,8*p+(120 if block=='melee' else 376)+f) for p in range(1,33) for f in range(8)]
 if block=='idle':return [(p,3,False,p+639) for p in range(1,41)]
 if block in DEATHS:return [(p,f,False,DEATHS[block][1]+8*p+f) for p in range(1,25) for f in range(8)]
 raise ValueError(block)
class Posing:
 def __init__(self):
  sys.path.insert(0,str(FOLDER));import finish_common
  self.helper=finish_common;self.receipt=json.loads((FOLDER/'final_receipt.json').read_text());self.turn=bpy.data.objects['Shared_Humanoid_Height'];self.loose=[bpy.data.objects[name] for d in self.receipt['deaths'].values() for name in d['objects'].values() if name and bpy.data.objects[name].parent is None];self.initial={o.name:o.matrix_basis.copy() for o in self.loose}
 def describe(self,block,phase,alt):return self.mapping(block,phase,alt)[0]
 def mapping(self,block,phase,alt):
  if block=='walk':return 'walk',1+2*phase+(1 if alt else 0)
  if block=='melee':return 'diagonal',1+(phase-1)*48/31
  if block=='idle':return ('ready',1+(phase-1)*80/14) if phase<16 else ('rest',1+(phase-16)*80/24)
  if block=='aim':
   # Native projectile phase 19 sits in the held middle aim. No fire VFX
   # invented here; the low/high and full firing bank are in the art registry.
   if phase<=8:return 'ready_to_aim',1+(phase-1)*24/7
   if phase<=24:return 'aim',1
   return 'aim_to_ready',1+(phase-25)*24/7
  return 'death_'+DEATHS[block][0],1+(phase-1)*89/23
 def pose(self,block,phase,alt):
  self.turn.rotation_euler.z=0
  for o in self.loose:o.matrix_basis=self.initial[o.name].copy()
  label,t=self.mapping(block,phase,alt);self.helper.pose(self.receipt,label,t)
  self.unturned={o.name:o.matrix_world.copy() for o in self.loose}
  # Render re-evaluates object F-curves even at the same scene frame. Freeze
  # this sampled snapshot before facing, or beauty resets to unturned world
  # transforms while the pre-render shadow keeps the intended rotation.
  for o in self.loose:o.animation_data_clear()
 def face(self,block,facing):
  angle=math.radians((3-facing)*45);self.turn.rotation_euler.z=angle;rot=Matrix.Rotation(angle,4,'Z')
  for o in self.loose:o.matrix_world=rot@self.unturned[o.name]
 def restore(self):
  self.turn.rotation_euler.z=0
  for o in self.loose:o.matrix_basis=self.initial[o.name].copy()
  self.helper.pose(self.receipt,'rest',1)
