"""Generate standalone sibling recipes from the tested R35 material workflow."""
from pathlib import Path
H=Path(__file__).resolve().parent
code=(H.parent/'design_r35/build.py').read_text().replace('R35','R36').replace('design_r35','design_r36')
start=code.index('def protect_silver_from_red(');end=code.index('variants=[]',start)
code=code[:start]+'''def protect_silver_from_red(mat,plate_mask=None):
 # Semantic plate regions, rather than color thresholds, separate silver
 # ornaments from brassy armor that otherwise resembles gold to R34.
 nt=mat.node_tree;mix=nt.nodes.get('Original gold metal becomes silver R34')
 if not mix:return
 old=mix.inputs[0].links[0].from_socket
 if plate_mask is None:plate_mask=nt.nodes['Dark_Metal_Only_On_Original_Plate_Fields_R8'].inputs[0].links[0].from_socket
 bindings=nt.nodes['Verified leather armor bindings mask R15'].outputs[0]
 guard=mathnode(mat,'MAXIMUM',mathnode(mat,'SUBTRACT',1,plate_mask),bindings)
 nt.links.new(mathnode(mat,'MULTIPLY',old,guard),mix.inputs[0])
'''+code[end:]
start=code.index("for trim,roundno in ");end=code.index('\nm={',start)
block=code[start:end]
block=block.replace("f'R36_Ruddy_{trim}_'","f'R36_{finish}_{trim}_'")
block=block.replace("protect_silver_from_red(mat)\n mat=copy_for('Mameluke_Lower_Helmet_R14')","protect_silver_from_red(mat,mask)\n mat=copy_for('Mameluke_Lower_Helmet_R14')")
block=block.replace("f'Mameluke_Deep_Ruddy_Red_{trim.title()}_Trim_R36.blend'","f'Mameluke_{finish.title()}_{trim.title()}_Trim_R36.blend'")
block=block.replace("f'ruddy_{trim}'","f'{finish}_{trim}'")
palettes="""for finish,LO,HI,MID in [
 ('brass',(.105,.09,.059,1),(.18,.156,.108,1),(.14,.121,.081,1)),
 ('charcoal',(.012,.013,.014,1),(.026,.029,.033,1),(.019,.021,.024,1))]:
"""
code=code[:start]+palettes+'\n'.join(' '+line for line in block.splitlines())+code[end:]
code=code[:code.index('\nm={')]+"""
m={'variants':variants,'plate_palettes_linear':{'brass':[[.105,.09,.059],[.18,.156,.108]],'charcoal':[[.012,.013,.014],[.026,.029,.033]]},'review_directory':str(D/'review'),'scope':'Four extra desaturated brass/charcoal black armor finishes, each gold or silver trim. All geometry/pose/cloth/team masks, PBR maps and original ornament masks preserved. Silver selector uses original plate and gold-binding region masks so brass plate color cannot be mistaken for trim. No sprite/game changes.','author_review':'pending','installed':False}
(H/'manifest.json').write_text(json.dumps(m,indent=2));print('## R36 four brass and charcoal trim variants saved',flush=True)
"""
code=code.replace('Deep ruddy-red plate finish, gold and silver trim, from R33/R34.','Desaturated brass and charcoal armor with both trims, from R33/R34.')
(H/'build.py').write_text(code)
verify=(H.parent/'design_r35/verify.py').read_text().replace('R35','R36').replace('both silver variants','four brass and charcoal variants')
(H/'verify.py').write_text(verify)
render=(H.parent/'design_r35/render.py').read_text().replace('R35','R36')
render=render.replace(",('helmet',(0,-.35,2.34),(-.6,1,-.35),.60,(750,750))",'')
(H/'render.py').write_text(render)
print('Prepared R36 sibling recipes')
