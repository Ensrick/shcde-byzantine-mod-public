from pathlib import Path
O=Path(__file__).resolve().parent
code=(O/'choose.py').read_text();assert code.count("O/'flank_search.json'")==1
exec(compile(code.replace("O/'flank_search.json'","O/'flank_search_c.json'"),str(O/'choose.py'),'exec'))
