"""Папки результатов: results/МОДЕЛЬ/{card.json, README.md, data/*.json, works/}. README.md в них собирает bench.py report."""
import datetime,json,os,re
from client import ROOT
VERSION="1"  # увеличьте, если поменялись задания или проверки: результаты разных версий сравнивать нельзя
BASE=ROOT+"/results"; NOTES="<!-- Ниже ваши заметки, bench.py report их не трогает -->"
AVG="Память за работой, средняя, ГиБ"; MAX="Память за работой, максимум, ГиБ"  # измеряет memory.py; в карточку вписывают вручную, если замера не было
CARD={"name":"","link":"","quant":"","size_gb":None,"server":"","hardware":"","memory_avg":"","memory_max":"","note":""}
LABEL={"name":"Модель","link":"Где взять","quant":"Сборка","size_gb":"Размер, ГБ","server":"Сервер","hardware":"Железо","memory_avg":AVG,"memory_max":MAX,"note":"Примечание"}
def load(f): return json.load(open(f,encoding="utf-8"))
def write(f,t):
    with open(f+".tmp","w",encoding="utf-8") as o: o.write(t)
    os.replace(f+".tmp",f)
def folder(name):
    if not re.fullmatch(r"\w[\w.-]*",name): raise SystemExit("В имени модели можно только буквы, цифры, точку, дефис и подчёркивание: это имя папки")
    d=f"{BASE}/{name}"; os.makedirs(d+"/data",exist_ok=True)
    if not os.path.exists(d+"/card.json"): write(d+"/card.json",json.dumps({**CARD,"name":name},ensure_ascii=False,indent=1)+"\n"); print("создана карточка, заполните её:",os.path.relpath(d+"/card.json",ROOT))
    return d
def clean(t,url=""):
    """Домашняя папка и адрес сервера не должны попасть в публичный репозиторий."""
    h=re.sub(r"^https?://|/.*$","",url); t=t.replace(os.path.expanduser("~"),"~")
    return t if not h or re.match(r"(127\.0\.0\.1|localhost)(:|$)",h) else t.replace(h,"SERVER").replace(h.split(":")[0],"SERVER")
def saver(m,suite,f):
    meta=dict(model=m.name,served=m.id.rstrip("/").split("/")[-1] if m.id.startswith(("/","~")) else m.id,suite=suite,bench=VERSION,date=datetime.date.today().isoformat(),settings=dict(fast=m.fast,think=m.think,agent=m.agent,parallel=m.parallel,context=m.context,inputs=sorted(m.sees)))
    return lambda x: write(f,clean(json.dumps({**meta,**x},ensure_ascii=False,indent=1),m.url)+"\n")
def failed(f):
    """Задачи, где хоть один повтор набрал не всё, и ролики: их сравнивает человек, баллов у них нет. Остальные задачи без автоматической оценки сюда не входят."""
    return list(dict.fromkeys(r["id"] for r in load(f)["res"] if r["score"] not in(1,None) or r.get("film")))
def rows(d,suites):
    """Строки таблицы одной модели: название -> значение."""
    T={}; W={}; V=set(); G={}; Y=[]
    for f in sorted(os.listdir(d+"/data")):
        if not f.endswith(".json") or f.endswith("-part.json"): continue
        x=load(f"{d}/data/{f}"); k=f[:-5].replace("-retry"," (повтор невыполненного)")+(" (не закончено)" if x.get("done") is False else ""); V.add(x.get("bench","?")); Y+=[x["memory"]] if x.get("memory") else []
        if x["suite"]=="speed":
            for p in x["prefill"]: T[f"Префил, вход около {round(p['prompt'],-3) or p['prompt']} ток"]=f"{p['prefill_tps']} ток/с"
            for p in x["parallel"]: T[f"Генерация, запросов сразу: {p['requests']}"]=f"{p['total_tps']} ток/с"
            continue
        for r in x["res"]:
            if r["score"] is not None: G.setdefault(r.get("group") or re.split("[:,]",suites[x["suite"]])[0]+k[len(x["suite"]):],[]).append(r["score"])
        W["Время: "+k]=f"{x['wall']/60:.1f} мин"
    for g,v in G.items(): T[g]=f"{sum(a==1 for a in v)}/{len(v)}, балл {100*sum(v)/len(v):.0f}%"
    ru=lambda v:f"{v:.1f}".replace(".",",")
    Y={AVG:ru(sum(y["avg_gib"]*y["samples"] for y in Y)/sum(y["samples"] for y in Y)),MAX:ru(max(y["max_gib"] for y in Y))} if Y else {}
    return {**T,**W},V,Y
def table(head,body): return "\n".join("| "+" | ".join(str(c).replace("|","\\|").replace("\n"," ") for c in r)+" |" for r in [head,["---"]*len(head),*body])
def parts(d):
    """Большие проекты по частям: что проходило сразу после своей части и что осталось рабочим в конце."""
    o=""; N={"site":"Сайт кинофестиваля","site3d":"3D-комната","game":"Игра","reel-effects":"Рилс с анимациями","reel-basic":"Базовый монтаж"}; n=lambda L:f"{sum(v for _,v in L)}/{len(L)}" if L else "—"
    for f in sorted(os.listdir(d+"/data")):
        if f.startswith("big-") and f.endswith(".json"):
            for r in load(f"{d}/data/{f}")["res"]:
                if r.get("steps"): o+=f"\n\n### {N[r['id']]}{' (повтор невыполненного)' if '-retry' in f else ''}\n\n"+table(["Часть","Сразу","В конце","Время"],[[x["part"],n(x["checks"]),n(x["final"]),f"{x['s']/60:.0f} мин"+(", не успела" if x["timeout"] else "")] for x in r["steps"]])
    return "\n\n## Большие проекты по частям\n\nСколько проверок проходило сразу после своей части и сколько осталось в готовой работе."+o if o else ""
def report(suites):
    M={}; V=set()
    L=["low","medium","high","xhigh"]  # уровни рассуждений одной модели идут от низкого к высокому, а не по алфавиту
    def order(m): h,_,e=m.rpartition("-"); return (h,L.index(e),"") if e in L else (m,-1,"")
    for m in sorted(os.listdir(BASE),key=order) if os.path.isdir(BASE) else []:
        d=f"{BASE}/{m}"
        if not os.path.exists(d+"/card.json") or not os.path.isdir(d+"/data"): continue
        T,v,y=rows(d,suites)
        if not T: continue
        c={**CARD,**load(d+"/card.json")}
        if y: c["memory_avg"],c["memory_max"]=y[AVG],y[MAX]
        V|=v; M[m]=(c,T); info=[(LABEL[k],c[k]) for k in CARD if c[k] not in("",None)]
        works=[f"- [{os.path.relpath(p,d)}]({os.path.relpath(p,d)})" for p,s,F in sorted(os.walk(d+"/works")) if p.count("/")-d.count("/")==3 and "work" in s]
        f=d+"/README.md"; old=open(f,encoding="utf-8").read().split(NOTES,1)[1] if os.path.exists(f) and NOTES in open(f,encoding="utf-8").read() else "\n"
        write(f,f"# {c['name'] or m}\n\n"+table(["Параметр","Значение"],info+[("Версия тестов",", ".join(sorted(v)))])+"\n\n## Результаты\n\n"+table(["Тест","Итог"],T.items())+parts(d)+("\n\n## Работы\n\n"+"\n".join(works) if works else "")+"\n\nОтветы и списки проверок лежат в [data](data).\n\n"+NOTES+old)
    if not M: raise SystemExit("В results/ пока нет прогонов")
    K=list(dict.fromkeys(k for _,T in M.values() for k in T)); K.sort(key=lambda k:k.startswith("Время: "))
    t=table(["Тест",*[f"[{c['name'] or m}]({m}/README.md)" for m,(c,_) in M.items()]],[[LABEL[k],*[(str(c[k]).replace(".",",") if k=="size_gb" else c[k]) or ("не измеряли" if k.startswith("memory") else "") for c,_ in M.values()]] for k in("quant","size_gb","memory_avg","memory_max","server","hardware") if k.startswith("memory") or any(c[k] for c,_ in M.values())]+[[k,*[T.get(k,"не запускали") for _,T in M.values()]] for k in K])
    warn="\n\n**Внимание:** прогоны сделаны на разных версиях тестов ("+", ".join(sorted(V))+"), сравнивать их напрямую нельзя." if len(V)>1 else ""
    f=BASE+"/README.md"; s=open(f,encoding="utf-8").read(); a,b="<!-- таблица -->","<!-- конец таблицы -->"
    write(f,s.split(a)[0]+a+"\n"+t+warn+"\n"+b+s.split(b)[1]); print(t+warn); audit()
def audit():
    """Последний взгляд перед публикацией: следы компьютера и слишком большие файлы."""
    h=os.path.expanduser("~").encode(); bad=[]
    for p,_,F in os.walk(BASE):
        for f in F:
            q=f"{p}/{f}"
            if os.path.islink(q): bad.append((q,"ссылка")); continue
            if os.path.getsize(q)>50e6: bad.append((q,"больше 50 МБ"))
            elif h in open(q,"rb").read(): bad.append((q,"есть путь к домашней папке"))
    for q,w in bad: print("ПРОВЕРЬТЕ ПЕРЕД ПУБЛИКАЦИЕЙ:",os.path.relpath(q,ROOT),w)
    return bad
