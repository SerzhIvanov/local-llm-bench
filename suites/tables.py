"""Сложные таблицы, уровни 1–5: модель читает таблицу как HTML или как картинку. Уровни 6–7 (книги Excel) в tables_xlsx.py.
Ответы считаются из исходных данных. По три варианта (seed) на уровень, чтобы нельзя было угадать."""
import json,os,random,re
from html import escape
from cases import js,n
SEEDS=(101,202,303); LEVEL={1:"простая таблица",2:"двухэтажная шапка и подытоги",3:"трёхэтажная шапка, единицы и сноски",4:"иерархия на две страницы с ошибкой в подытоге",5:"пять связанных таблиц с исправлениями"}
def f(x,d=0): return f"{x:,.{d}f}".replace(","," ").replace(".",",").replace("-","−")
class Tab:
    def __init__(s,title): s.title=title; s.rows=[]; s.note=""
    def add(s,*c,head=False,cls=""): s.rows.append((head,cls,[x if isinstance(x,tuple) else (x,1,1) for x in c]))   # ячейка: текст, строк, колонок
    def html(s): return f"<h3>{escape(s.title)}</h3>\n<table>\n"+"\n".join(f"<tr{f' class={c}' if c else ''}>"+"".join(f"<{'th' if h else 'td'}"+(f' rowspan="{r}"' if r>1 else "")+(f' colspan="{k}"' if k>1 else "")+f">{escape(str(t)).replace(chr(160),'&nbsp;')}</{'th' if h else 'td'}>" for t,r,k in cs)+"</tr>" for h,c,cs in s.rows)+"\n</table>"+(f"\n<p>{escape(s.note)}</p>" if s.note else "")
CITY=["Казань","Омск","Пермь","Томск","Уфа","Самара","Тула","Псков"]; NAMES=["Анна","Борис","Вера","Глеб","Дина","Егор"]
def l1(r):
    t=Tab("Заказы за ноябрь 2026"); t.add("№","Дата","Менеджер","Город","Кол-во","Цена, ₽","Скидка, %","Сумма, ₽",head=True); D=[]; M=NAMES[:4]; C=CITY[:3]
    for i in range(16): q,p,s=r.randint(1,20),r.randrange(200,5000,50),r.choice([0,0,5,10]); D.append((1200+i*3,r.randint(1,30),r.choice(M),r.choice(C),q,p,s,q*p*(100-s)//100))
    for x in D: t.add(x[0],f"{x[1]:02}.11.2026",x[2],x[3],x[4],f(x[5]),x[6] or "—",f(x[7]))
    a=max(D,key=lambda x:x[7]); m,c=r.choice([(x[2],x[3]) for x in D])
    return [t],[("sum",f"сумма заказов менеджера {m} из города {c}, ₽",sum(x[7] for x in D if x[2:4]==(m,c))),("max_no","номер заказа с самой большой суммой",a[0]),("disc","сколько заказов со скидкой",sum(x[6]>0 for x in D)),("qty","сколько единиц продано за 1–15 ноября включительно",sum(x[4] for x in D if x[1]<=15))]
def l2(r):
    t=Tab("Продажи по отделам, тыс. ₽"); Q=["I квартал","II квартал","III квартал"]; I=["Кофе","Выпечка","Подарки","Чай"]; O=["Центр","Север","Восток","Юг"]
    t.add(("Отдел",2,1),("Товар",2,1),*[(q,1,2) for q in Q],head=True); t.add(*["План","Факт"]*3,head=True); D={}
    for o in O:
        P=r.sample(I,3)
        for k,i in enumerate(P): v=[(p:=r.randint(80,900),max(20,p+r.randint(-110,170))) for _ in Q]; D[o,i]=v; t.add(*([(o,3,1)] if k==0 else []),i,*[f(x) for a in v for x in a])
        t.add((f"Итого {o}",1,2),*[f(sum(D[o,i][q][j] for i in P)) for q in range(3) for j in(0,1)],cls="sum")
    t.add(("Всего",1,2),*[f(sum(v[q][j] for v in D.values())) for q in range(3) for j in(0,1)],cls="sum")
    i=max(I,key=lambda i:(sum(k[1]==i for k in D),i)); done={o:sum(a[1] for (x,_),v in D.items() if x==o for a in v)/sum(a[0] for (x,_),v in D.items() if x==o for a in v) for o in O}
    return [t],[("item",f"факт по товару «{i}» во всех отделах за II квартал, тыс. ₽",sum(v[1][1] for (o,x),v in D.items() if x==i)),("worst","отдел с самым низким выполнением плана за все три квартала",min(done,key=done.get)),("always","сколько строк товаров, где факт не ниже плана в каждом квартале",sum(all(b>=a for a,b in v) for v in D.values())),("gap","на сколько тыс. ₽ факт III квартала по всем отделам отличается от плана (со знаком, минус если ниже)",sum(v[2][1]-v[2][0] for v in D.values()))]
def l3(r):
    t=Tab("Филиалы: выручка, затраты, сотрудники"); G={"Первая группа":CITY[:3],"Вторая группа":CITY[3:6]}; H=[(y,h) for y in(2025,2026) for h in(1,2)]; A=[c for g in G.values() for c in g]
    t.add(("Регион",3,1),("Город",3,1),("2025",1,6),("2026",1,6),head=True); t.add(*[(f"{h}-е полугодие",1,3) for _,h in H],head=True); t.add(*["Выручка, млн ₽","Затраты, тыс. ₽","Сотрудников"]*4,head=True)
    D={(c,h):[r.randrange(20,200)*100,r.randrange(15,170)*100,r.randint(4,60)] for c in A for h in H}; gone=r.sample(sorted(D),3); K=[k for k in D if k not in gone]; n1=r.choice(K); n2=r.choice([k for k in K if k!=n1 and D[k][1]>4000]); n3=r.choice([k for k in K if k not in(n1,n2)])
    D[n1][0]=r.randrange(5,30)*500; D[n3][0]=-r.randrange(3,20)*100   # n1: пять месяцев; n3: возвраты больше продаж
    true={k:[v[0]*(6/5 if k==n1 else 1),v[1]-(400 if k==n2 else 0),v[2]] for k,v in D.items() if k not in gone}
    for g,cs in G.items():
        for j,c in enumerate(cs):
            R=[]
            for h in H:
                v=D[c,h]
                if (c,h) in gone: R.append(("не работал",1,3)); continue
                a=f(abs(v[0])/1000,1); R+=[(f"({a})" if v[0]<0 else a)+("¹" if (c,h)==n1 else ""),f(v[1])+("²" if (c,h)==n2 else ""),v[2]]
            t.add(*([(g,len(cs),1)] if j==0 else []),c,*R)
    t.note="¹ Выручка внесена за 5 месяцев из 6; за полугодие принимать среднюю месячную, умноженную на 6. ² В затраты по ошибке включены 400 тыс. ₽ аренды другого филиала, вычесть. Число в скобках отрицательное: возвраты превысили продажи."
    prof=lambda c,H_:sum(true[c,h][0]-true[c,h][1] for h in H_ if (c,h) in true); y26=[h for h in H if h[0]==2026]; c=n2[0]; s=[v[2] for k,v in true.items() if k[0]==gone[0][0]] or [0]
    return [t],[("profit",f"прибыль города {c} за оба года с учётом сносок, тыс. ₽",round(prof(c,H))),("best","город с самой большой прибылью за 2026 год с учётом сносок",max(A,key=lambda c:prof(c,y26))),("staff",f"среднее число сотрудников в городе {gone[0][0]} по тем полугодиям, когда он работал, до 1 знака",round(sum(s)/len(s)+1e-9,1)),("rev",f"выручка всех филиалов за {n1[1][1]}-е полугодие {n1[1][0]} года с учётом сносок, тыс. ₽",round(sum(v[0] for k,v in true.items() if k[1]==n1[1])))]
def l4(r):
    MN=["Янв","Фев","Мар","Апр","Май","Июн"]; REG={"Запад":["Тула","Псков"],"Поволжье":["Казань","Самара"],"Сибирь":["Омск","Томск"]}; ST=iter(r.sample(["Лесной","Речной","Садовый","Горный","Полевой","Озёрный","Луговой","Морской","Северный","Южный","Заречный","Степной"],12)); D={}; T=[]
    for g,cs in REG.items():
        for c in cs:
            for _ in range(2):
                s=next(ST)
                for k in r.sample(["Еда","Одежда","Дом","Игры"],3): D[g,c,s,k]=[None if r.random()<.05 else r.randint(20,400) for _ in MN]
    S=lambda f_:[sum(v[m] or 0 for k,v in D.items() if f_(k)) for m in range(6)]; bc=r.choice([c for cs in REG.values() for c in cs]); bm=r.randrange(6); good=S(lambda k:k[1]==bc)[bm]; bad=good+r.choice([-90,-60,70,110])
    P=[]; line=lambda d,name,v:P.append(("\u00a0"*4*d+name,v))
    for g,cs in REG.items():
        line(0,g,S(lambda k:k[0]==g))
        for c in cs:
            v=S(lambda k:k[1]==c); v[bm]=bad if c==bc else v[bm]; line(1,"г. "+c,v)
            for s in dict.fromkeys(k[2] for k in D if k[1]==c):
                line(2,f"Магазин «{s}»",S(lambda k:k[2]==s))
                for k,v in D.items():
                    if k[2]==s: line(3,k[3],v)
    cut=len(P)//2; ts=[]
    for i,(a,b) in enumerate(((0,cut),(cut,len(P)))):
        t=Tab("Оборот сети за полугодие, тыс. ₽"+(" (продолжение, лист 2)" if i else ", лист 1")); t.add(("Подразделение",2,1),("2026",1,6),("Итого",2,1),head=True); t.add(*MN,head=True)
        for name,v in P[a:b]: t.add(name,*["н/д" if x is None else f(x) for x in v],f(sum(x or 0 for x in v)))
        ts.append(t)
    ts[1].note="Строка подразделения содержит сумму вложенных строк. «н/д»: данных нет, в суммах не участвует."
    k=r.choice(["Еда","Одежда","Дом","Игры"]); m=r.randrange(6); stores=list(dict.fromkeys(x[2] for x in D)); gr={s:(lambda v:v[5]-v[0])(S(lambda x:x[2]==s)) for s in stores}
    if len(set(gr.values()))<len(gr): return l4(r)
    return ts,[("bad_city","в подытоге какого города есть ошибка (сумма магазинов не сходится)",bc),("bad_month","в каком месяце эта ошибка (Янв…Июн)",MN[bm]),("right","каким должно быть это число, тыс. ₽",good),("cat",f"оборот категории «{k}» по всей сети за {MN[m]}, тыс. ₽",sum(v[m] or 0 for x,v in D.items() if x[3]==k)),("nd","в скольких магазинах есть хотя бы одно «н/д»",len({x[2] for x,v in D.items() if None in v})),("grow","магазин с самым большим ростом оборота от января к июню, тыс. ₽ (название)",max(gr,key=gr.get))]
def l5(r):
    SK=["А-10","Б-20","В-30","Г-40"]; CL=[("Кафе «Мята»","розница"),("Отель «Бриз»","опт"),("Школа № 8","бюджет"),("Клуб «Старт»","опт")]; PR={s:[r.randrange(40,300,5) for _ in range(3)] for s in SK}; cur={s:r.choice(["USD","CNY"]) for s in SK}; FX={"USD":[92,95,97],"CNY":[12,13,14]}; TI=[(1,9),(10,49),(50,10**9)]; DS={k:[a,a+r.choice([3,5]),a+r.choice([8,10,12])] for k,a in(("розница",0),("опт",r.choice([4,5])),("бюджет",r.choice([2,3])))}
    per=lambda d:0 if d<=10 else 1 if d<=20 else 2; S=[]
    for i in range(20): S.append(dict(no=501+i,d=r.randint(1,30),c=r.randrange(4),s=r.choice(SK),q=r.choice([r.randint(1,9),r.randint(10,49),r.randint(50,90)])))
    raw=[dict(x) for x in S]; a,b,c,d=r.sample(range(20),4); S[a]["q"]=r.choice([q for q in(8,9,10,12,48,49,50,55) if q!=S[a]["q"]]); S[b]["s"]=r.choice([s for s in SK if s!=S[b]["s"]]); S[c]["dead"]=True; S[d]["d"]=r.choice([x for x in range(1,31) if per(x)!=per(S[d]["d"])])
    def cost(x): g=PR[x["s"]][per(x["d"])]*FX[cur[x["s"]]][per(x["d"])]*x["q"]; k=DS[CL[x["c"]][1]][next(i for i,(lo,hi) in enumerate(TI) if lo<=x["q"]<=hi)]; return g,g*k
    t1=Tab("Таблица 1. Отгрузки, ноябрь 2026"); t1.add("Накладная","Дата","Клиент","Артикул","Кол-во",head=True); [t1.add(x["no"],f"{x['d']:02}.11",CL[x["c"]][0],x["s"],x["q"]) for x in raw]
    t2=Tab("Таблица 2. Цена за единицу, в валюте артикула"); t2.add(("Артикул",2,1),("Валюта",2,1),("Действует в ноябре",1,3),head=True); t2.add("1–10","11–20","21–30",head=True); [t2.add(s,cur[s],*PR[s]) for s in SK]
    t3=Tab("Таблица 3. Курс, ₽ за единицу валюты"); t3.add("Дни ноября","USD","CNY",head=True); [t3.add(z,FX["USD"][i],FX["CNY"][i]) for i,z in enumerate(("1–10","11–20","21–30"))]
    t4=Tab("Таблица 4. Скидка, %"); t4.add(("Тип клиента",2,1),("Количество в накладной",1,3),head=True); t4.add("1–9","10–49","от 50",head=True); [t4.add(k,*v) for k,v in DS.items()]; t4.note="Типы: "+"; ".join(f"{a}: {b}" for a,b in CL)+"."
    t5=Tab("Таблица 5. Исправления к таблице 1"); t5.add("Накладная","Что исправить",head=True); [t5.add(z,w) for z,w in r.sample([(raw[a]["no"],f"количество {S[a]['q']}"),(raw[b]["no"],f"артикул {S[b]['s']}"),(raw[c]["no"],"аннулирована"),(raw[d]["no"],f"дата {S[d]['d']:02}.11, цену и курс брать на новую дату")],4)]
    L=[x for x in S if not x.get("dead")]; T={x["no"]:cost(x) for x in L}; tot=lambda F:sum(100*T[x["no"]][0]-T[x["no"]][1] for x in L if F(x))/100; k=S[a]["c"]; big=max(T,key=lambda z:100*T[z][0]-T[z][1])
    return [t1,t2,t3,t4,t5],[("client",f"к оплате от клиента {CL[k][0]} за все накладные, ₽",tot(lambda x:x["c"]==k)),("total","к оплате всего от всех клиентов, ₽",tot(lambda x:True)),("discount","сколько всего составила скидка, ₽",sum(v[1] for v in T.values())/100),("big","номер накладной с самой большой суммой к оплате",big),("fixed",f"к оплате по накладной {S[d]['no']}, ₽",tot(lambda x:x["no"]==S[d]["no"]))]
GEN={1:l1,2:l2,3:l3,4:l4,5:l5}
def num(x):
    if isinstance(x,(int,float)) and not isinstance(x,bool): return float(x)
    s=re.sub(r"[^\d.\-]","",n(str(x)).replace("−","-"))
    try: return float(s)
    except ValueError: return None
def same(a,b):
    if isinstance(b,str): z=lambda s:re.sub(r"[^\w]","",n(s)).removeprefix("магазин"); return a is not None and z(b) in(z(a),z(a).removeprefix("г"))
    v=num(a); return v is not None and abs(v-b)<=.011
def make(level,seed): return GEN[level](random.Random(seed*10+level))
def check(Q):
    def g(t):
        d=js(t); d=d if isinstance(d,dict) else {}; return [(q,same(d.get(k),v)) for k,q,v in Q]
    return g
CSS="body{margin:24px;font:15px Arial;color:#111;background:#fff}table{border-collapse:collapse;margin:0 0 18px}td,th{border:1px solid #777;padding:4px 8px}th{background:#eef;text-align:center}.sum td{background:#f4f4f4;font-weight:bold}h3{margin:6px 0}p{max-width:1000px}"
def page(ts): return f"<!doctype html><html lang=ru><meta charset=utf-8><style>{CSS}</style><body>"+"\n".join(t.html() for t in ts)
def ask(Q): return 'Ответь на вопросы по таблицам. Верни только JSON с этими ключами, числа без пробелов и единиц:\n{'+", ".join(f'"{k}": {q}' for k,q,_ in Q)+"}"
def cases():
    C=[]
    for lv in GEN:
        for s in SEEDS:
            ts,Q=make(lv,s); g=f"таблицы {lv}: {LEVEL[lv]}"
            C.append(dict(id=f"tab{lv}_html_{s}",group=g+", HTML",files=(),mode="think",mt=32000,prompt="\n".join(t.html() for t in ts)+"\n\n"+ask(Q),check=check(Q)))
            C.append(dict(id=f"tab{lv}_img_{s}",group=g+", картинка",files=(f"tables/t{lv}-{s}.png",),mode="think",mt=32000,prompt=ask(Q),check=check(Q)))
    return C
