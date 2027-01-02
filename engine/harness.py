"""Один запуск агента: чистая папка, песочница без интернета, выбранный харнес, проверка результата."""
import json,os,re,shutil,signal,subprocess,sys,time
from box import box
from gate import Gate
from client import ROOT
H=os.path.dirname(os.path.abspath(__file__)); PY=sys.executable; RUNS=os.path.realpath(os.environ.get("BENCH_RUNS") or "/tmp")+"/llm-bench"
NM=os.environ.get("BENCH_NODE_MODULES") or ROOT+"/engine/node_modules"; CHROME=os.environ.get("BENCH_CHROME_PORT","9333"); SHOP=os.environ.get("BENCH_SHOP_PORT","18099"); PREVIEW=os.environ.get("BENCH_PREVIEW_PORT","18500")
RULES="""# Рабочие правила
1. Прочитай все входные файлы целиком, прежде чем начинать.
2. Выпиши для себя все явные требования: имена файлов, форматы, числа, ограничения.
3. Считай кодом, а не в уме.
4. Перед завершением открой каждый результат заново, сверь со списком требований и исправь недочёты.
5. Интернета нет, спросить некого. Если данных не хватает, запиши своё допущение в результат.
"""
def node():
    n=shutil.which("node")
    if not n: raise SystemExit("Нужен Node.js 22 или новее")
    return os.path.realpath(n)
def profile(root,ports,extra=()):
    up=lambda p:os.path.dirname(os.path.dirname(p)); rd=[root,up(node()),up(PY),sys.prefix,sys.base_prefix,os.path.realpath(NM),H+"/office_mcp.py",*extra]
    q=lambda p:json.dumps(p,ensure_ascii=False)
    return "(version 1)(allow default)\n(deny network-outbound)(allow network-outbound "+"".join(f'(remote ip "localhost:{p}")' for p in ports)+'(literal "/private/var/run/syslog"))\n'+f'(deny file-write*)(allow file-write* (subpath {q(root)})(regex #"^/dev/"))\n(deny file-read* (subpath "/Users")(subpath {q(ROOT)})(subpath {q(RUNS)}))(allow file-read* '+"".join(f"(subpath {q(p)})" for p in dict.fromkeys(rd))+f')(allow file-read-metadata (subpath "/Users")(subpath {q(ROOT)})(subpath {q(RUNS)}))'
def qwen(m,g,root,a):
    q=root+"/home/.qwen"; os.makedirs(q,exist_ok=True); mcp={}; cli=NM+"/@qwen-code/qwen-code/cli.js"
    if not os.path.exists(cli): raise SystemExit("Qwen Code не найден: выполните npm install --prefix engine или задайте BENCH_NODE_MODULES")
    if a.get("office"): mcp["office"]={"command":PY,"args":[H+"/office_mcp.py"],"env":{"OFFICE_STATE":root+"/office.json"},"trust":True}
    if a.get("browser"): mcp["chrome-devtools"]={"command":node(),"args":[os.path.realpath(NM+"/.bin/chrome-devtools-mcp"),"--browserUrl","http://127.0.0.1:"+CHROME,"--no-usage-statistics","--screenshotFormat","jpeg","--screenshotQuality","70"],"trust":True}
    if a.get("rules"): open(q+"/QWEN.md","w").write(a["rules"])
    e=m.agent.get("effort","medium"); u=g.url
    json.dump({"$version":4,"security":{"auth":{"selectedType":"openai"},"folderTrust":{"enabled":False}},"privacy":{"usageStatisticsEnabled":False},"general":{"enableAutoUpdate":False},"model":{"name":m.id,"reasoningEffort":e,"baseUrl":u},"modelProviders":{"openai":[{"id":m.id,"name":m.id,"envKey":"LOCAL_KEY","baseUrl":u,"generationConfig":{"contextWindowSize":m.context,"timeout":600000,"modalities":{"image":"image" in m.sees},"samplingParams":{**m.agent.get("sampling",{}),"reasoning_effort":e}}}]},"mcpServers":mcp},open(q+"/settings.json","w"),ensure_ascii=False,indent=1)
    return [node(),cli,"--approval-mode","yolo","--output-format","stream-json","--max-wall-time",str(a["limit"]),"--max-session-turns",str(a["turns"]),a["prompt"]],{}
def custom(spec):
    def f(m,g,root,a):
        if a.get("office") or a.get("browser"): raise RuntimeError("этому харнесу нужен свой способ подключить MCP, см. engine/harness.md")
        s=lambda x:x.replace("{prompt}",a["prompt"]).replace("{url}",g.url).replace("{model}",m.id).replace("{home}",root+"/home").replace("{effort}",m.agent.get("effort","medium"))
        for p,t in spec.get("files",{}).items(): p=root+"/home/"+p; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,"w").write(s(t if isinstance(t,str) else json.dumps(t,ensure_ascii=False)))
        return [s(x) for x in spec["cmd"]],{k:s(v) for k,v in spec.get("env",{}).items()}
    return f
def get(name):
    if name=="qwen": return qwen
    f=ROOT+"/harnesses.json"; d=json.load(open(f)) if os.path.exists(f) else {}
    if name not in d: raise SystemExit(f"Харнеса {name} нет. Встроенный: qwen, свои описываются в harnesses.json")
    return custom(d[name])
class Runner:
    def __init__(s,m,harness="qwen",tag=""): s.m=m; s.h=get(harness); s.g=Gate(m); s.base=f"{RUNS}/{m.name}-{harness}{tag}"; m.id
    def new(s,name):
        root=f"{s.base}/{name}"; shutil.rmtree(root,ignore_errors=True)
        for x in("work","home","tmp"): os.makedirs(f"{root}/{x}")
        return root
    def go(s,root,prompt,limit=900,turns=80,cwd=None,**a):
        cmd,env=s.h(s.m,s.g,root,dict(prompt=prompt,limit=limit,turns=turns,**a)); ports=[s.g.port]+([CHROME,SHOP,PREVIEW] if a.get("browser") else []); s.g.take()
        E={"HOME":root+"/home","PATH":f"{os.path.dirname(PY)}:{os.path.dirname(node())}:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin","TMPDIR":root+"/tmp","LOCAL_KEY":"local","LANG":"ru_RU.UTF-8","NO_PROXY":"*","PYTHONDONTWRITEBYTECODE":"1",**env}; t=time.time(); to=False
        with open(root+"/out.jsonl","w") as o,open(root+"/err.txt","w") as e:
            p=subprocess.Popen([*box(profile(root,ports)),*cmd],cwd=cwd or root+"/work",env=E,stdin=subprocess.DEVNULL,stdout=o,stderr=e,start_new_session=True)
            try: p.wait(limit+60)
            except subprocess.TimeoutExpired: to=True
            finally:
                try: os.killpg(p.pid,signal.SIGKILL)
                except ProcessLookupError: pass
                except PermissionError: p.kill()
                p.wait()
        dt=time.time()-t; fin=""; tools={}; bad=0
        for l in open(root+"/out.jsonl",errors="replace"):
            try: x=json.loads(l)
            except Exception: continue
            if not isinstance(x,dict): continue
            if x.get("type")=="assistant":
                for c in x["message"].get("content") or []:
                    if c.get("type")=="tool_use": tools[c["name"]]=tools.get(c["name"],0)+1
            if x.get("type")=="user": bad+=sum(isinstance(c,dict) and bool(c.get("is_error")) for c in x["message"].get("content") or [])
            if x.get("type")=="result": fin=str(x.get("result") or x.get("error") or "")
        fin=fin or open(root+"/out.jsonl",errors="replace").read()[-6000:]
        return dict(s=round(dt,1),timeout=to,rc=p.returncode,tools=tools,tool_errors=bad,text=fin,**s.g.take())
def judge(check,*a):
    try: k=check(*a)
    except Exception as e: k=[("проверка: "+repr(e)[:120],False)]
    return k,round(sum(bool(v) for _,v in k)/len(k),4)
def show(n,r): print(f"{n} {'ГОТОВО' if r['score']==1 else 'оценивает человек' if r['score'] is None else r['score']} {r['s']:.0f}s запросов {r['requests']} ток {r['tokens_in']}/{r['tokens_out']} ошибок инструментов {r['tool_errors']} {'ВРЕМЯ ВЫШЛО ' if r['timeout'] else ''}{[a for a,b in r['checks'] if not b] or ''}",flush=True)
def scenarios(m,S,reps,save,harness="qwen",only=None,limit=900,turns=80,rules=None):
    import urllib.request
    R=[]; w=Runner(m,harness); t0=time.time()
    for i in range(reps):
        for n in only or S:
            s=S[n]
            if s.get("vision") and "image" not in m.sees: print(n,"пропущено: модель не видит картинки"); continue
            root=w.new(f"{n}-{i}"); d=root+"/work"; s["setup"](d)
            if s.get("browser"): urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(f"http://127.0.0.1:{SHOP}/reset",b""),timeout=10).read()
            r=w.go(root,s["prompt"],s.get("limit",limit),s.get("turns",turns),office=s.get("office"),browser=s.get("browser"),rules=rules or s.get("rules")); r["checks"],r["score"]=judge(s["check"],d,r["text"]) if s.get("check") else ([],None)
            r.update(id=n,rep=i); R.append(r); show(f"{n}#{i}",r); save(dict(harness=harness,effort=m.agent.get("effort"),wall=round(time.time()-t0,1),res=R))
