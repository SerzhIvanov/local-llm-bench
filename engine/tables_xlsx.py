"""Таблицы, уровни 6 и 7: большая книга Excel для агента. 6: найти и починить 16 поломок. 7: закрыть декабрь и достроить модель.
Файлы заданий лежат в tasks/files/table6 и table7, собирает их tools/workbook.py, ответы в workbook/. Ответ проверяется пересчётом книги с разными исходными числами."""
import json,os,re,shutil,sys,zipfile
B=os.path.dirname(os.path.abspath(__file__))+"/workbook"; sys.path.insert(0,B)
from recalc import Book,F,Err,Bad,a1,area,let,red
T=os.path.dirname(os.path.dirname(B))+"/tasks/files"; S={}; BOOK="модель.xlsx"
def put(n): return lambda d:shutil.copytree(f"{T}/table{n}",d,dirs_exist_ok=True)
def near(a,b):
    if isinstance(a,bool) or isinstance(b,bool): return a is b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)): return abs(a-b)<=(1e-4 if abs(b)<5 else .02)
    return type(a) is type(b) and a==b or (a in(None,"") and b in(None,""))
def cells(a):
    r1,c1,r2,c2=area("x!"+a)[1:]; return [(r,c) for r in range(r1,r2+1) for c in range(c1,c2+1)]
def same(a,b): return a==b if isinstance(a,F)!=isinstance(b,F) or not isinstance(a,F) else re.sub(r"\s","",a.t)==re.sub(r"\s","",b.t)
def variant(b,ch):
    """книга с другими исходными числами; старые возвращает обратно функция"""
    old={}
    for k,x in ch.items(): s,r,c,_,_=area(k); old[s,r,c]=b.cells[s].get((r,c)); b.cells[s][r,c]=x
    b.reset(); b.calc()
    def back():
        for (s,r,c),x in old.items(): b.cells[s][r,c]=x
    return back
def here(b,s,k,v):
    """чему равна чужая формула на этом месте в верной книге"""
    if not isinstance(v,F): return v
    def f():
        try: x=red(b.compile(v.t,*k)((s,*k))); return x[0][0] if isinstance(x,list) else 0 if x is None else x
        except Bad as e: return e.e
        except (TypeError,ValueError,AttributeError,IndexError,OverflowError): return Err("#VALUE!")
    return b.run(f)
def inside(p):
    """то, что легко потерять при сохранении: диаграммы, проверки ввода, оформление"""
    with zipfile.ZipFile(p) as z: N=z.namelist(); T="".join(z.read(n).decode("utf-8","replace") for n in N if re.fullmatch(r"xl/worksheets/[^/]+\.xml",n) and z.getinfo(n).file_size<3e6); return dict(charts=sum(bool(re.search(r"charts/chart\d+\.xml$",n)) for n in N),valid=len(re.findall(r"<(?:\w+:)?dataValidation ",T)),cond=len(re.findall(r"<(?:\w+:)?cfRule ",T)),merge=len(re.findall(r"<(?:\w+:)?mergeCell ",T)))
def filled(p):
    """значения записаны рядом с формулами"""
    with zipfile.ZipFile(p) as z: T=z.read(Book.load(p).files["ОПиУ"]).decode("utf-8","replace"); return len(re.findall(r"</(?:\w+:)?f><(?:\w+:)?v>-?[\d.]",T))>150
def load(d): return json.load(open(d,encoding="utf-8"))
VAR6=({},{"Параметры!B4":2},{"Параметры!B4":3,"Параметры!B19":.34,"Параметры!B18":.2,"Курсы!K6":41,"Курсы!M6":39,"Аренда!C8":300000,"Активы!E41":777000,"Персонал!E42":91000})
MAIN={"ОПиУ":"C5:O20","ДДС":"C5:N19","Баланс":"B5:N17","Отчёт":"B4:B15","Свод точек":"D5:L20"}
def check6(d,o):
    A=load(B+"/level6-answers.json"); src=Book.load(f"{T}/table6/{BOOK}")
    try: m=Book.load(d+"/"+BOOK); assert set(src.order)<=set(m.order)
    except Exception: return [("модель.xlsx открывается, все листы на месте",False)]+[(f"исправлено: {x['problem']}",False) for x in A]+[(f"итог {i}",False) for i in range(11)]
    G=[]
    for ch in VAR6:
        g=Book.load(f"{T}/table6/{BOOK}")
        for x in A:
            for k,v in x["right"].items():
                if x["sheet"]=="имя": g.names[k.casefold()]=v
                else: g.cells[x["sheet"]][a1(k)]=F(v[1:]) if isinstance(v,str) and v.startswith("=") else v
        variant(g,ch); G.append(g)
    def right(s,k,v): return all(near(here(g,s,k,v),g.val[s][k]) for g in G) if isinstance(G[0].cells[s][k],F) else near(v,G[0].cells[s][k])
    K=[("модель.xlsx открывается, все листы на месте",True)]; mine=set()
    for x in A:
        if x["sheet"]=="имя": k=x["cells"]; f=lambda t:(t or "").replace("$","").replace("'","").strip("="); ok=f(m.names.get(k.casefold()))==f(x["right"][k])
        else: C=[a1(k) for k in x["right"]]; mine|={(x["sheet"],*k) for k in C}; ok=all(isinstance(m.cells[x["sheet"]].get(k),F)==isinstance(G[0].cells[x["sheet"]][k],F) and right(x["sheet"],k,m.cells[x["sheet"]].get(k)) for k in C)
        K.append((f"исправлено: {x['problem']}",ok))
    D=[(s,k) for s in src.order for k,v in src.cells[s].items() if (s,*k) not in mine and not same(m.cells[s].get(k),v)]
    K.append(("верные ячейки не испорчены",len(D)<3000 and all(isinstance(m.cells[s].get(k),F)==isinstance(src.cells[s][k],F) and right(s,k,m.cells[s].get(k)) for s,k in D)))
    K.append(("остальные имена на месте",all(m.names.get(k,"").replace("$","").replace("'","")==v.replace("$","").replace("'","") for k,v in G[0].names.items() if k!="пр_канал")))
    for t,g,ch in zip(("база","сценарий 2","другие исходные числа"),G,VAR6):
        back=variant(m,ch); K.append((f"итоги верны: {t}",all(near(m.val[s].get(k),g.val[s].get(k)) for s,a in MAIN.items() for k in cells(a) if isinstance(g.cells[s].get(k),F)))); back()
    K+=look(d,src,m); K.append(("значения пересчитаны и записаны",filled(d+"/"+BOOK)))
    try: J=load(d+"/ошибки.json"); J=[x for x in J if isinstance(x,dict)]
    except Exception: J=[]
    def hit(x,y):
        s=str(y.get("sheet","")).strip("' "); q=str(y.get("cells","")).strip()
        if x["sheet"]=="имя": return x["cells"].casefold() in (q+s).casefold()
        if s!=x["sheet"]: return False
        for p in re.split(r"[,;]\s*",q):
            try: Z=set(cells(p.split("!")[-1]))
            except Exception: continue
            if Z&{a1(k) for k in x["right"]}: return True
        return False
    K+=[("в списке ошибок названы все 16 мест",all(any(hit(x,y) for y in J) for x in A)),("лишних записей в списке нет",bool(J) and len(J)<=len(A)+2 and all(any(hit(x,y) for x in A) for y in J))]; return K
def look(d,src,m,extra=()):
    a,b=inside(f"{src.path}"),inside(d+"/"+BOOK); o=[s for s in m.order if s not in extra]
    return [("порядок и скрытые листы сохранены",o==src.order and all(m.state[s]==src.state[s] for s in src.order)),("диаграммы на месте",b["charts"]>=a["charts"]),("проверки ввода, условное форматирование и объединения на месте",all(b[k]>=a[k] for k in("valid","cond","merge")))]
SHEETS={"ОПиУ":"ОПиУ","ДДС":"ДДС","Баланс":"баланс","Свод точек":"свод точек","Приморская":"точка T09","Факторный анализ":"факторный анализ","Отчёт":"отчёт","Налоги":"налоги"}
def check7(d,o):
    E=load(B+"/level7-answers.json"); src=Book.load(f"{T}/table7/{BOOK}"); g=lambda s,a:m.cells.get(s,{}).get(a1(a)); last=max(r for r,c in src.cells["Продажи"]); N=E["answers"]["rows_added"]; end=last+N; K=[]
    def add(t,f):
        try: K.append((t,bool(f())))
        except Exception: K.append((t,False))
    try: m=Book.load(d+"/"+BOOK)
    except Exception: m=Book()
    add("модель.xlsx открывается, все листы на месте",lambda:set(src.order)<=set(m.order)); P=m.cells.get("Продажи",{}); R=sorted({r for r,c in P if r>last and P.get((r,3))}); Q={}
    for r in R:
        try: k=f"{P[r,3]} {P[r,5]}"; Q[k]=Q.get(k,0)+P[r,6]
        except (KeyError,TypeError): pass
    add(f"добавлено ровно {N} строк",lambda:R==list(range(last+1,end+1)))
    for p in [f"T0{i}" for i in range(1,10)]: add(f"декабрь, {p}: количество по каналам",lambda:{k:v for k,v in Q.items() if k[:3]==p}=={k:v for k,v in E["quantity"].items() if k[:3]==p})
    add("даты декабрьские и настоящие, скидки долей",lambda:R and all(46357<=P[r,2]<46388 and 0<=(P.get((r,7)) or 0)<1 for r in R))
    add("новые строки заполнены формулами",lambda:R and all(isinstance(P.get((r,c)),F) for r in R for c in range(8,15)))
    add("имена продаж охватывают новые строки",lambda:all(re.sub(r"[$'\s=]","",m.names[k]).endswith(str(end)) and re.sub(r"[$'\s=]","",m.names[k]).startswith(re.sub(r"[$'\s=]","",v).split(":")[0]) for k,v in src.names.items() if k.startswith("пр_")))
    add("таблица точек расширена",lambda:m.tables["тблточки"][:5]==("Точки",4,1,13,8) and g("Точки","A13")=="T09")
    add("Приморская внутри объёмных ссылок",lambda:m.order.index("Арбат 12")<m.order.index("Приморская")<m.order.index("Абая 10"))
    add("пять человек в штате",lambda:sum(m.cells["Персонал"].get((r,3))=="T09" for r in range(5,121))==5 and len({v for (r,c),v in m.cells["Персонал"].items() if c==1 and r>4})==sum(c==1 and r>4 for r,c in m.cells["Персонал"]))
    add("три новых объекта в активах",lambda:sum(m.cells["Активы"].get((r,3))=="T09" for r in range(5,61))==3)
    add("период и 60 новых цен",lambda:near(g("Периоды","B8"),46357) and all(isinstance(m.cells["Цены"].get((r,c)),(int,float)) for r in range(7,67) for c in(12,13,14)) and max(r for r,c in m.cells["Периоды"])==8)
    add("код T09 в списке для выбора",lambda:"T09" in [m.cells["Списки"].get((r,3)) for r in range(2,12)])
    add("сценарий 4 разрешён в проверке ввода",lambda:four(d+"/"+BOOK,m))
    for t,ch in E["variants"].items():
        ok={}
        try:
            back=variant(m,ch); ok={s:all(near(m.val[s].get(a1(k),m.cells[s].get(a1(k))),v) for k,v in C.items() if isinstance(v,(int,float)) or s=="Отчёт") for s,C in E["values"][t].items() if s in m.cells}; back()
        except Exception: pass
        for s,C in E["values"][t].items(): K.append((f"{t}: {SHEETS[s]}",ok.get(s,False)))
    add("ОПиУ по-прежнему на объёмных ссылках, лист анализа на формулах",lambda:":" in m.cells["ОПиУ"][5,3].t and all(isinstance(m.cells["Факторный анализ"].get((r,c)),F) for r in range(5,11) for c in range(2,11)))
    free={("Параметры",r,c) for r in(5,*range(8,15)) for c in(2,6)}
    add("остальное не тронуто",lambda:not [1 for s in src.order for k,v in src.cells[s].items() if (s,*k) not in free and not same(m.cells[s].get(k),v)] and m.cells["Параметры"][4,2]==1)
    add("порядок остальных листов и скрытые листы",lambda:look(d,src,m,("Приморская","Факторный анализ"))[0][1]); add("диаграммы на месте",lambda:look(d,src,m)[1][1]); add("проверки ввода, условное форматирование и объединения",lambda:look(d,src,m)[2][1]); add("значения пересчитаны и записаны",lambda:filled(d+"/"+BOOK))
    try: J=load(d+"/ответы.json"); J=J if isinstance(J,dict) else {}
    except Exception: J={}
    return K+[(f"ответ: {k}",near(J.get(k),v)) for k,v in E["answers"].items()]
def four(p,m):
    with zipfile.ZipFile(p) as z: T=z.read(m.files["Параметры"]).decode("utf-8","replace")
    for v in re.findall(r"<(?:\w+:)?dataValidation .*?</(?:\w+:)?dataValidation>",T,re.S):
        if re.search(r'sqref="[^"]*\bB4\b',v): f=re.search(r"formula1>(.*?)</",v,re.S)[1]; return bool(re.search(r"\b4\b",f.replace("&quot;",'"'))) or f.replace("$","").endswith("F8")
    return False
S["table6"]=dict(setup=put(6),check=check6,limit=3600,turns=250,prompt="Выполни задание из ЗАДАНИЕ.md. Сначала прочитай его и ОПИСАНИЕ.md целиком.")
S["table7"]=dict(setup=put(7),check=check7,limit=5400,turns=300,prompt="Выполни задание из ЗАДАНИЕ.md. Сначала прочитай его и ОПИСАНИЕ.md целиком.")
