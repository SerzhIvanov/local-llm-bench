"""Большие задачи: агент делает готовую вещь, автоматическая проверка ею пользуется, снимки идут в слепое сравнение.
Сайт, комната, игра и монтаж видео делаются с нуля по частям: план разбит на файлы, на каждую часть новый вызов с чистым контекстом в той же папке (Ralph loop)."""
import glob,json,os,shutil,subprocess,sys,time
from concurrent.futures import ThreadPoolExecutor
from harness import Runner,H,RULES,PREVIEW,node,show
B=H+"/big"; WEB=("game","site","site3d"); REEL=("reel-effects","reel-basic"); LIM={"slides":3600,**dict.fromkeys(("site","site3d","game",*REEL),2700)}  # секунд на вызов; у всего, кроме презентации, вызов это одна часть
PROFILES=dict(bare=dict(rules=None,eyes=False),rules=dict(rules=RULES,eyes=False),eyes=dict(rules=RULES,eyes=True))
LOOK="6. Посмотри на результат глазами: открой страницу в браузере через chrome-devtools, сделай снимки на компьютере и телефоне, исправь то, что видно.\n"  # только там, где браузер есть
DOC=dict(game="game",site="site",site3d="room-3d",slides="slides",**{n:n for n in REEL})
STEP="""Большой проект делается по частям. Каждую часть выполняет новый вызов, который не помнит прошлых, поэтому всё нужное лежит в файлах этой папки.

1. Прочитай `plan/00-project.md`, затем `NOTES.md`, если он есть, затем `plan/{f}`.
2. Посмотри, что уже сделано в папке, и выполни часть {k} из {N}: `plan/{f}`. Она должна быть готова целиком.
3. Проверь каждый пункт «Готово, когда» этой части и убедись, что сделанное раньше работает.
4. Запиши в `NOTES.md` до десяти строк для следующего вызова: что сделано, где это в коде, что осталось нерешённым.

В папке `plan` ничего не меняй."""
PAGE="\n\nПосмотреть страницу можно так: python3 -m http.server {port} --bind 127.0.0.1"
READ=("1. Прочитай все входные файлы целиком, прежде чем начинать.","1. Прочитай целиком файлы, названные в задании, прежде чем начинать."); A="<!-- задание: отсюда и до конца пометки текст получает модель -->\n"; Z="<!-- конец задания -->"
def text(n):
    """Текст для модели лежит в tasks/*.md между пометками: люди и модель читают одно и то же."""
    s=open(f"{H}/../tasks/{DOC[n]}.md",encoding="utf-8").read(); return s.split(A,1)[1].split(Z,1)[0]
def plan(n): return sorted(os.path.basename(f) for f in glob.glob(f"{H}/../tasks/{DOC[n]}/[0-9]*.md"))
def step(n,f,k): return (STEP+(PAGE if n in WEB else "")).format(f=f,k=k,N=len(plan(n))-1,port=PREVIEW)
def need(n): return json.load(open(f"{B}/{n}/parts.json",encoding="utf-8")) if n in WEB else {}
def ready(n):
    """Есть ли съёмка для монтажа: её можно заменить своей."""
    return n not in REEL or all(os.path.exists(f"{B}/{n}/inputs/{x}") for x in("source.mp4","words.json"))
def setup(n,d):
    if os.path.isdir(f"{B}/{n}/inputs"): shutil.copytree(f"{B}/{n}/inputs",d,dirs_exist_ok=True)
    if n=="reel-effects" and not os.path.exists(d+"/tools/person"): subprocess.run(["swiftc","-O",f"{B}/{n}/person.swift","-o",d+"/tools/person"],check=True,capture_output=True)
def film(d):
    """Монтаж оценивает человек. Здесь только факты: открывается ли ролик, сколько длится, есть ли звук."""
    f=d+"/final.mp4"
    try:
        J=json.loads(subprocess.run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",f],capture_output=True,text=True,timeout=60,check=True).stdout); V=next(s for s in J["streams"] if s["codec_type"]=="video")
        e=subprocess.run(["ffmpeg","-hide_banner","-i",f,"-vn","-af","ebur128","-f","null","-"],capture_output=True,text=True,timeout=300).stderr; I=e[e.rindex("Summary"):].split("I:")[1].split()[0] if "Summary" in e else None
        return dict(seconds=round(float(J["format"]["duration"]),1),size=f"{V['width']}x{V['height']}",fps=V["avg_frame_rate"],lufs=I)
    except Exception as x: return dict(error="ролика нет или он не открывается: "+repr(x)[:120])
def check(n,d,out):
    os.makedirs(out,exist_ok=True); web=n in WEB
    try: r=subprocess.run([node() if web else sys.executable,f"{B}/{n}/check."+("mjs" if web else "py"),d,out],capture_output=True,text=True,timeout=600)
    except subprocess.TimeoutExpired: return [("проверка уложилась в 10 минут",False)],"время вышло"
    try: return [tuple(x) for x in json.loads(r.stdout.split("RES")[-1])],r.stderr[-3000:]
    except Exception: return [("проверка запустилась",False)],(r.stderr or r.stdout)[-3000:]
def take(d,o,skip=()):
    os.makedirs(o)
    for f in sorted(set(os.listdir(d))-set(skip)-{"node_modules","plan"}): (shutil.copytree if os.path.isdir(f"{d}/{f}") else shutil.copy2)(f"{d}/{f}",f"{o}/{f}",**({"symlinks":True} if os.path.isdir(f"{d}/{f}") else {"follow_symlinks":False}))
def steps(w,n,i,root,p):
    """Части по порядку. После каждой копия работы: потом видно, что получилось сразу, а что сломалось позже."""
    d=root+"/work"; P=plan(n); L=[]; old=f"{w.base}/steps-{n}-{i}"; shutil.rmtree(old,ignore_errors=True); web=n in WEB; rules=p["rules"] and p["rules"].replace(*READ)+(LOOK if p["eyes"] and web else "")
    for k,f in enumerate(P[1:],1):
        setup(n,d); shutil.rmtree(d+"/plan",ignore_errors=True); os.makedirs(d+"/plan")
        for x in P[:k+1]: shutil.copy2(f"{H}/../tasks/{DOC[n]}/{x}",d+"/plan/"+x)
        r=w.go(root,step(n,f,k),LIM[n],250,rules=rules,browser=p["eyes"] and web); shutil.copy2(root+"/out.jsonl",f"{root}/out-{f[:2]}.jsonl"); web and take(d,f"{old}/{f[:-3]}"); L.append(dict(part=f[:-3],**r))
        print(f"  {n}#{i} часть {k}/{len(P)-1} {f[:-3]} {r['s']:.0f}s запросов {r['requests']} ток {r['tokens_in']}/{r['tokens_out']}{' ВРЕМЯ ВЫШЛО' if r['timeout'] else ''}",flush=True)
    setup(n,d); return L,old
def then(n,L,old,final):
    """Проверка копий: к каждой части относятся свои проверки из parts.json."""
    N=need(n); done=dict(final)
    with ThreadPoolExecutor(3) as ex: C=list(ex.map(lambda x:{} if not N.get(x['part']) else dict(check(n,f"{old}/{x['part']}",f"{old}/{x['part']}-shots")[0]),L[:-1]))+[done]
    for x,c in zip(L,C): own=N.get(x["part"],[]); x["checks"]=[[a,bool(c.get(a))] for a in own]; x["final"]=[[a,bool(done.get(a))] for a in own]
    shutil.rmtree(old,ignore_errors=True)
def run(m,reps,save,harness="qwen",only=None,profile="eyes",keep=None):
    p=PROFILES[profile]; w=Runner(m,harness,"-"+profile); R=[]; t0=time.time()
    for i in range(reps):
        for n in only or LIM:
            if not ready(n): print(n,f"пропущено: положите съёмку и расшифровку в engine/big/{n}/inputs"); continue
            root=w.new(f"big-{n}-{i}"); d=root+"/work"; setup(n,d); before=set(os.listdir(d)); o=f"{keep}/{n}-{i}"; L=None
            if n!="slides": L,old=steps(w,n,i,root,p); r={k:sum(x[k] for x in L) for k in("requests","tokens_in","tokens_out","tool_errors","cut")}; r.update(s=round(sum(x["s"] for x in L),1),model_s=round(sum(x["model_s"] for x in L),1),max_context=max(x["max_context"] for x in L),timeout=any(x["timeout"] for x in L),rc=L[-1]["rc"],text=L[-1]["text"],errors=[e for x in L for e in x["errors"]][:5],steps=L)
            else: r=w.go(root,text(n),LIM[n],400,rules=p["rules"])
            shutil.rmtree(o,ignore_errors=True); take(d,o+"/work",before)
            if n in REEL: r.update(checks=[],score=None,film=film(d)); print(f"  {n}: {r['film']}",flush=True)
            else: r["checks"],r["log"]=check(n,d,o+"/shots")
            if L: then(n,L,old,r["checks"])
            if n not in REEL: r["score"]=round(sum(bool(v) for _,v in r["checks"])/len(r["checks"]),4)
            r.update(id=n,rep=i,profile=profile); R.append(r); show(f"{n}#{i} [{profile}]",r)
            for x in (L or []) if n in WEB else []: print(f"  {x['part']}: сразу {sum(v for _,v in x['checks'])}/{len(x['checks'])}, в конце {sum(v for _,v in x['final'])}/{len(x['final'])}",flush=True)
            save(dict(harness=harness,profile=profile,effort=m.agent.get("effort"),wall=round(time.time()-t0,1),res=R))
