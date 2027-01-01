"""Большие задачи: агент делает готовую вещь, автоматическая проверка ею пользуется, снимки идут в слепое сравнение."""
import json,os,shutil,subprocess,sys,time
from harness import Runner,H,RULES,PREVIEW,node,show
B=H+"/big"; WEB=("game","site","site3d"); LIM=dict(game=10800,site=7200,site3d=7200,slides=3600,video=3600)
PROFILES=dict(bare=dict(rules=None,eyes=False),rules=dict(rules=RULES,eyes=False),eyes=dict(rules=RULES+"6. Посмотри на результат глазами: открой страницу в браузере через chrome-devtools, сделай снимки на компьютере и телефоне, исправь то, что видно.\n",eyes=True))
DOC=dict(game="game",site="site",site3d="room-3d",slides="slides",video="video"); A="<!-- задание: отсюда и до конца пометки текст получает модель -->\n"; Z="<!-- конец задания -->"
def text(n):
    """Текст для модели лежит в tasks/*.md между пометками: люди и модель читают одно и то же."""
    s=open(f"{H}/../tasks/{DOC[n]}.md",encoding="utf-8").read(); return s.split(A,1)[1].split(Z,1)[0]
def setup(n,d):
    if n=="video":
        sys.path.insert(0,B+"/video"); import prep; prep.run(d)
    elif os.path.isdir(f"{B}/{n}/inputs"): shutil.copytree(f"{B}/{n}/inputs",d,dirs_exist_ok=True)
def check(n,d,out):
    os.makedirs(out,exist_ok=True); web=n in WEB
    try: r=subprocess.run([node() if web else sys.executable,f"{B}/{n}/check."+("mjs" if web else "py"),d,out],capture_output=True,text=True,timeout=600)
    except subprocess.TimeoutExpired: return [("проверка уложилась в 10 минут",False)],"время вышло"
    try: return [tuple(x) for x in json.loads(r.stdout.split("RES")[-1])],r.stderr[-3000:]
    except Exception: return [("проверка запустилась",False)],(r.stderr or r.stdout)[-3000:]
def run(m,reps,save,harness="qwen",only=None,profile="rules",keep=None):
    p=PROFILES[profile]; w=Runner(m,harness,"-"+profile); R=[]; t0=time.time()
    for i in range(reps):
        for n in only or LIM:
            root=w.new(f"big-{n}-{i}"); d=root+"/work"; setup(n,d); before=set(os.listdir(d)); prompt=text(n)+(f"\n\nПосмотреть страницу можно так: python3 -m http.server {PREVIEW} --bind 127.0.0.1" if n in WEB else "")
            r=w.go(root,prompt,LIM[n],400,rules=p["rules"],browser=p["eyes"] and n in WEB); o=f"{keep}/{n}-{i}"; shutil.rmtree(o,ignore_errors=True); os.makedirs(o+"/work")
            for f in sorted(set(os.listdir(d))-before-{"node_modules"}): (shutil.copytree if os.path.isdir(f"{d}/{f}") else shutil.copy2)(f"{d}/{f}",f"{o}/work/{f}",**({"symlinks":True} if os.path.isdir(f"{d}/{f}") else {"follow_symlinks":False}))
            r["checks"],r["log"]=check(n,d,o+"/shots"); r["score"]=round(sum(bool(v) for _,v in r["checks"])/len(r["checks"]),4); r.update(id=n,rep=i,profile=profile); R.append(r); show(f"{n}#{i} [{profile}]",r); save(dict(harness=harness,profile=profile,effort=m.agent.get("effort"),wall=round(time.time()-t0,1),res=R))
