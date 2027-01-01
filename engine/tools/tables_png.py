"""Рисует картинки для уровней 1–5 в engine/assets/tables. Нужны Node 22 и Chrome."""
import os,subprocess,sys,tempfile
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,R+"/engine"); import tables
o=R+"/engine/assets/tables"; os.makedirs(o,exist_ok=True)
with tempfile.TemporaryDirectory() as d:
    for l in tables.GEN:
        for s in tables.SEEDS: open(f"{d}/t{l}-{s}.html","w",encoding="utf-8").write(tables.page(tables.make(l,s)[0]))
    subprocess.run(["node",R+"/engine/tools/tables_png.mjs",d,o],check=True)
