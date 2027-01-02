"""Проверяет сами проверки: эталон должен проходить, пустой результат нет. Модель не нужна."""
import os,shutil,subprocess,sys,tempfile
from concurrent.futures import ThreadPoolExecutor
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,R+"/engine"); sys.dont_write_bytecode=True
import bigtasks,projects,json
def reel(n,d):
    """У монтажа нет эталона: проверяем, что материалы на месте, инструмент собирается, а факты о ролике читаются."""
    if not bigtasks.ready(n): return n,None,"нет своей съёмки в inputs"
    w=f"{d}/{n}"; os.makedirs(w); no="error" in bigtasks.film(w); bigtasks.setup(n,w); subprocess.run(["ffmpeg","-v","error","-y","-t","3","-i",w+"/source.mp4","-c","copy",w+"/final.mp4"],check=True); x=bigtasks.film(w); ok=no and 2<x.get("seconds",0)<4 and bool(x["lufs"]); W=json.load(open(w+"/words.json"))
    L=[v for p in W["phrases"] for v in p["words"]]; ok&=all(a["from"]<a["to"]<=b["from"]+.001 for a,b in zip(L,L[1:])) and L[-1]["to"]<=W["seconds"]
    if n=="reel-effects":
        subprocess.run(["ffmpeg","-v","error","-y","-ss","134","-t","0.3","-i",w+"/source.mp4","-an",w+"/a.mp4"],check=True)
        for k,f in(("mask","m.mp4"),("hand","h.json")): ok&=subprocess.run([sys.executable,w+"/tools/person.py",k,w+"/a.mp4",f"{w}/{f}"],capture_output=True).returncode==0
        ok=ok and any(json.load(open(w+"/h.json")))
    return n,ok,f"материалы на месте, слов {len(L)}"
def big(n,d):
    if n in bigtasks.REEL: return reel(n,d)
    e=f"{d}/{n}-empty"; w=f"{d}/{n}"; os.makedirs(w); os.makedirs(e); bigtasks.setup(n,w); ref=f"{bigtasks.B}/{n}/ref"
    if n in bigtasks.WEB: shutil.copytree(ref,w,dirs_exist_ok=True); open(e+"/index.html","w").write("<h1>пусто</h1>")
    else:
        r=subprocess.run([sys.executable,ref+"/make.py",w],capture_output=True,text=True)
        if "No module named 'pptx'" in r.stderr: return n,None,"нет python-pptx"
        if r.returncode: return n,False,r.stderr[-300:]
    k,log=bigtasks.check(n,w,w+"-shots"); z=[v for _,v in bigtasks.check(n,e,e+"-shots")[0]]
    if n in bigtasks.WEB:
        N=bigtasks.need(n); T=sorted(x for L in N.values() for x in L)  # каждая проверка отнесена ровно к одной части, и такая часть есть
        if T!=sorted(a for a,_ in k) or not set(N)<={f[:-3] for f in bigtasks.plan(n)[1:]}: return n,False,f"parts.json не совпадает: {set(T)^{a for a,_ in k}}"
    return n,all(v for _,v in k) and sum(z)<=.34*max(1,len(k)),f"эталон {sum(v for _,v in k)}/{len(k)}, пустой {sum(z)}; "+", ".join(a for a,v in k if not v)
bad=0
import cases
k=[v for _,v in cases.py(["f(2)==4"])("```python\ndef f(x): return x*2\n```")]+[not v for _,v in cases.py(["f(2)==4"])("```python\ndef f(x): return x\n```")]+[not v for _,v in cases.py(["len(f())>0"])(f"```python\nimport os\ndef f(): return os.listdir({os.path.expanduser('~')!r})\n```")]
bad+=not all(k); print("ок  " if all(k) else "ПЛОХО","код модели запускается и не видит домашнюю папку",k,flush=True)
with tempfile.TemporaryDirectory() as d:
    for n in projects.P: x=projects.names(n); ok=bool(x) and all(x.values()); bad+=not ok; print("ок  " if ok else "ПЛОХО",n,f"эталон {sum(x.values())}/{len(x)}",flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tests/solve_tables.py"],capture_output=True,text=True); miss="No module named 'openpyxl'" in r.stderr; bad+=r.returncode!=0 and not miss; print("пропуск" if miss else "ок  " if r.returncode==0 else "ПЛОХО","таблицы 6–7","нет openpyxl" if miss else r.stdout.replace("\n","; "),flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tools/files.py","--check"],capture_output=True,text=True); bad+=r.returncode!=0; print("ок  " if r.returncode==0 else "ПЛОХО",r.stdout.strip(),r.stderr[-300:],flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tests/check_meetings.py"],capture_output=True,text=True); bad+=r.returncode!=0; print("ок  " if r.returncode==0 else "ПЛОХО","созвоны: верные ответы проходят, неверные нет",r.stderr[-300:],flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tests/check_results.py"],capture_output=True,text=True); bad+=r.returncode!=0; print("ок  " if r.returncode==0 else "ПЛОХО","папки результатов",r.stderr[-300:],flush=True)
    r=subprocess.run([sys.executable,R+"/engine/tools/describe.py","--check"],capture_output=True,text=True); bad+=r.returncode!=0; print("ок  " if r.returncode==0 else "ПЛОХО",r.stdout.strip(),r.stderr[-300:],flush=True)
    with ThreadPoolExecutor(3) as ex:
        for n,ok,t in ex.map(lambda n:big(n,d),bigtasks.LIM): bad+=ok is False; print("пропуск" if ok is None else "ок  " if ok else "ПЛОХО",n,t,flush=True)
sys.exit(bool(bad))
