"""Проверяет сами проверки: эталон должен проходить, пустой результат нет. Модель не нужна."""
import os,shutil,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,R+"/engine"); sys.dont_write_bytecode=True
import bigtasks,projects,json
def big(n,d):
    e=f"{d}/{n}-empty"; w=f"{d}/{n}"; os.makedirs(w); os.makedirs(e); bigtasks.setup(n,w); ref=f"{bigtasks.B}/{n}/ref"
    if n in bigtasks.WEB: shutil.copytree(ref,w,dirs_exist_ok=True); open(e+"/index.html","w").write("<h1>пусто</h1>")
    else:
        r=subprocess.run([sys.executable,ref+"/make.py",w],capture_output=True,text=True)
        if "No module named 'pptx'" in r.stderr: return n,None,"нет python-pptx"
        if r.returncode: return n,False,r.stderr[-300:]
    k,log=bigtasks.check(n,w,w+"-shots"); z=[v for _,v in bigtasks.check(n,e,e+"-shots")[0]]
    return n,all(v for _,v in k) and sum(z)<=.34*max(1,len(k)),f"эталон {sum(v for _,v in k)}/{len(k)}, пустой {sum(z)}; "+", ".join(a for a,v in k if not v)
bad=0
import cases
k=[v for _,v in cases.py(["f(2)==4"])("```python\ndef f(x): return x*2\n```")]+[not v for _,v in cases.py(["f(2)==4"])("```python\ndef f(x): return x\n```")]+[not v for _,v in cases.py(["len(f())>0"])(f"```python\nimport os\ndef f(): return os.listdir({os.path.expanduser('~')!r})\n```")]
bad+=not all(k); print("ок  " if all(k) else "ПЛОХО","код модели запускается и не видит домашнюю папку",k,flush=True)
with tempfile.TemporaryDirectory() as d:
    for n in projects.P: x=projects.names(n); ok=bool(x) and all(x.values()); bad+=not ok; print("ок  " if ok else "ПЛОХО",n,f"эталон {sum(x.values())}/{len(x)}",flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tests/solve_tables.py"],capture_output=True,text=True); miss="No module named 'openpyxl'" in r.stderr; bad+=r.returncode!=0 and not miss; print("пропуск" if miss else "ок  " if r.returncode==0 else "ПЛОХО","таблицы 6–7","нет openpyxl" if miss else r.stdout.replace("\n","; "),flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tests/check_meetings.py"],capture_output=True,text=True); bad+=r.returncode!=0; print("ок  " if r.returncode==0 else "ПЛОХО","созвоны: верные ответы проходят, неверные нет",r.stderr[-300:],flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tests/check_results.py"],capture_output=True,text=True); bad+=r.returncode!=0; print("ок  " if r.returncode==0 else "ПЛОХО","папки результатов",r.stderr[-300:],flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tools/describe.py","--check"],capture_output=True,text=True); bad+=r.returncode!=0; print("ок  " if r.returncode==0 else "ПЛОХО",r.stdout.strip(),r.stderr[-300:],flush=True)
    with ThreadPoolExecutor(3) as ex:
        for n,ok,t in ex.map(lambda n:big(n,d),bigtasks.LIM): bad+=ok is False; print("пропуск" if ok is None else "ок  " if ok else "ПЛОХО",n,t,flush=True)
sys.exit(bool(bad))
