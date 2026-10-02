"""Build this candidate without writing to any source or production cache."""
import os,sys,json,shutil,hashlib
from pathlib import Path
import bpy,numpy as np
from mathutils import Vector
R=Path(__file__).resolve().parents[4];HERE=Path(__file__).parent
OUT=R/'art/cataphract/review/varangian_torso_r1'
sys.path[:0]=[str(HERE),str(R/'runtime/preview/tools'),str(R/'art/hoplite/sprites'),str(R/'art/tools'),str(R/'art/cataphract/candidates/barding_r3')]
os.environ['CLOAK_CHECKS']='0'
import unit_cataphract_kenchoo as unit
import render_sprites as rs
from fitted_armor import Armor
from fit import load,HIDE

def build():
 cfg=json.loads((R/'art/hoplite/sprites/sprite_config.json').read_text())
 rs.setup_render(cfg,8);rs.setup_lights(cfg,cfg['lighting']['preset'])
 scene=bpy.context.scene;scene.render.threads=2;scene.render.use_motion_blur=False;scene.render.use_border=False
 if bpy.data.objects.get('Ground'):bpy.data.objects['Ground'].hide_render=True
 OUT.mkdir(parents=True,exist_ok=True);(OUT/'_work').mkdir(exist_ok=True)
 p=unit.Posing();p.cloth_cache=OUT/'_work/source_cloak';p.cloth_cache.mkdir(exist_ok=True)
 for fam in 'AB':
  name=f'cloth_{p.fingerprint[:16]}_idle_{fam}.npz'
  src=R/'art/cataphract/review/rest_idle_r1/_work/cloth_cache'/name
  assert src.exists(),('Missing protected source cache',src)
  shutil.copyfile(src,p.cloth_cache/name)
 p.pose('idle_A',1,False)
 protected={o.name:hashlib.sha256(np.array([list(v.co) for v in o.data.vertices],dtype=np.float64).tobytes()).hexdigest()
            for o in p.st.objects()+[p.shield.obj] if o.type=='MESH' and o not in (p.st.skirt.obj,p.st.plume.obj,p.st.reins)}
 poses=[]
 for phase in range(1,13):
  p.pose('idle_A',phase,False);poses.append(np.array([list(map(list,b.matrix_basis)) for b in p.st.sc.rig.pose.bones]))
 p.pose('idle_A',1,False);armor=Armor(p);torso,fit=load(p.st.sc.rig)
 return p,armor,torso,cfg,fit,protected,np.array(poses)

def show(p,armor,phase):
 p.st.sc.tt.rotation_euler.z=0;p.pose('idle_A',phase,False);armor.enable(True)
 for name in HIDE:
  if bpy.data.objects.get(name):bpy.data.objects[name].hide_render=True
 p.st.team_colour((.800,.109,.219));p.cloak.tint((.800,.109,.219));p.shield.tint((.800,.109,.219))
 bpy.context.view_layer.update()
