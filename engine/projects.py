"""Разработка в готовом проекте: задачи идут по одной, каждую принимают скрытые тесты. studio: задачи друг за другом в одном проекте. dispatch: каждая задача на чистой копии."""
import glob,json,os,shutil,subprocess,sys,time
from box import box
from harness import Runner,H,PY,profile,judge,show
FOOT="\n\nТермины в GLOSSARY.md, порядок проверки в README.md. Напиши тесты к своей доработке, весь набор тестов проекта должен проходить. Не меняй поведение, о котором в задаче не сказано."
P={"studio":dict(tickets="docs/work/studio/issues/*.md",chain=True),"dispatch":dict(tickets="tickets/*.md",chain=False)}
def hidden(name,root,w):
    f=root+"/tmp/hidden.py"; shutil.copy(f"{H}/{name}/hidden.py",f)
    r=subprocess.run([*box(profile(root,[1])),PY,"-B",f],cwd=w,env={"PATH":"/usr/bin:/bin","HOME":root+"/tmp","TMPDIR":root+"/tmp","LANG":"ru_RU.UTF-8","PYTHONIOENCODING":"utf-8"},capture_output=True,text=True,timeout=120); os.unlink(f)
    try: return json.loads(r.stdout.split("RES")[-1])
    except Exception: return {}
def names(name):
    """полный список проверок берём с эталона, чтобы упавший импорт не выглядел как «нечего проверять»"""
    import tempfile
    root=os.path.realpath(tempfile.mkdtemp()); os.makedirs(root+"/tmp"); w=root+"/work"; shutil.copytree(f"{H}/{name}/base",w); shutil.copytree(f"{H}/{name}/ref",w,dirs_exist_ok=True)
    try: return hidden(name,root,w)
    finally: shutil.rmtree(root,ignore_errors=True)
def suite(w,root): return subprocess.run([*box(profile(root,[1])),PY,"-B","-m","unittest","discover","-s","tests","-t","."],cwd=w,env={"PATH":"/usr/bin:/bin","HOME":root+"/tmp","TMPDIR":root+"/tmp","PYTHONIOENCODING":"utf-8"},capture_output=True,text=True,timeout=300).returncode==0
def pick(name,only):
    """Какие описания давать модели. Номер можно писать как 2 или dispatch-2. Если задачи идут друг за другом, они повторяются все: следующая опирается на прошлые."""
    c=P[name]; T=sorted(glob.glob(f"{H}/{name}/base/{c['tickets']}")); K=[os.path.basename(f).lstrip("0")[0] for f in T]
    if not only: return list(zip(K,T))
    want={str(x).removeprefix(name+"-") for x in only}
    if want-set(K): raise SystemExit("Нет задач: "+", ".join(sorted(want-set(K))))
    return [(k,f) for k,f in zip(K,T) if c["chain"] or k in want]
def run(m,name,reps,save,harness="qwen",only=None,limit=3600):
    c=P[name]; ref=names(name); assert ref and all(ref.values()),"эталон не проходит свои проверки"; R=[]; r=Runner(m,harness); t0=time.time(); T=pick(name,only)
    for i in range(reps):
        root=None
        for k,f in T:
            if root is None or not c["chain"]: root=r.new(f"{name}-{i}" if c["chain"] else f"{name}-{k}-{i}"); w=root+"/work"; shutil.rmtree(w); shutil.copytree(f"{H}/{name}/base",w)
            x=r.go(root,"Выполни задачу из этого описания.\n\n"+open(f).read()+FOOT,limit,200); h=hidden(name,root,w); x["checks"]=[(a,bool(h.get(a))) for a in ref if a[0]==k]+[("тесты проекта",suite(w,root))]; x["score"]=round(sum(v for _,v in x["checks"])/len(x["checks"]),4); x.update(id=f"{name}-{k}",rep=i)
            if c["chain"]: x["broken_before"]=[a for a in ref if a[0]<k and not h.get(a)]
            R.append(x); show(f"{name}-{k}#{i}",x); save(dict(harness=harness,effort=m.agent.get("effort"),wall=round(time.time()-t0,1),res=R))
