"""Таблицы, уровни 6 и 7: книги Excel для агента. 6: расчётная ведомость из связанных листов. 7: свод филиалов, у которых листы устроены по-разному."""
import datetime as D,json,os,random,re,zipfile
from xlsx import Sheet,save,col
S={}
def rj(d):
    try: return json.load(open(d+"/result.json",encoding="utf-8"))
    except Exception: return None
def near(a,b,e=.011):
    try: return not isinstance(a,bool) and abs(float(a)-b)<=e
    except (TypeError,ValueError): return False
# ---------- уровень 6
def pay(seed=606):
    r=random.Random(seed); F=["Орлова","Белов","Зимина","Котов","Лаптева","Рогов","Сомова","Титов","Уварова","Фомин","Чайкина","Шубин","Юрьева","Якушев","Гусева","Демин","Ершова","Жуков"]; DEP={"Кухня":["Горячий цех","Холодный цех"],"Зал":["Официанты","Бар"],"Доставка":["Курьеры"]}
    wd=[d for d in range(1,31) if D.date(2026,11,d).weekday()<5]; hol={4}; norm=[d for d in wd if d not in hol]; E=[]; it=iter(F)
    for dep,us in DEP.items():
        for u in us:
            for _ in range(4 if u in("Горячий цех","Официанты","Курьеры") else 3): E.append(dict(tab=100+len(E)*7,name=next(it),dep=dep,unit=u,grade=r.choice(["A","B","C"])))
    for e in E:
        e["old"]=r.randrange(60,140)*1000; e["from"]=r.choice([None,None,9,16]); e["new"]=e["old"]+r.randrange(5,25)*1000 if e["from"] else None; T={}
        for d in range(1,31): T[d]="В" if d not in norm else "Я"
        k=r.choice([0,0,1,2]); a=r.choice(norm[:-6])
        if k: 
            for d in range(a,a+r.randint(2,6)):
                if d in norm: T[d]={1:"Б",2:"О"}[k]
        for d in r.sample([d for d in range(1,31) if T[d]=="В"],r.choice([0,0,1,2])): T[d]="РВ"
        for d in r.sample([d for d in norm if T[d]=="Я"],r.choice([0,1,2])): T[d]=r.choice(["Я4","П"])
        e["T"]=T; e["kpi"]=r.choice([62,79,80,94,95,104,110,111,125]); e["ded"]=r.choice([0,0,0,1500,3200])
    gone=E[5]; gone["fired"]=13
    for d in range(14,31): gone["T"][d]=""
    raw={e["tab"]:dict(e["T"]) for e in E}; fix=[]   # лист «Исправления» меняет табель
    for e in r.sample([e for e in E if e is not gone],3): d=r.choice([d for d in norm if e["T"][d]=="Я"]); e["T"][d]="П"; fix.append((e["tab"],d,"П"))
    B={"A":[0,10,15,20],"B":[0,8,12,18],"C":[0,5,10,15]}; band=lambda k:0 if k<80 else 1 if k<95 else 2 if k<=110 else 3; N=len(norm); R={}
    for e in E:
        kop=0
        for d,c in e["T"].items():
            o=(e["new"] if e["from"] and d>=e["from"] else e["old"]); day=o*100/N; kop+={"Я":1,"Я4":.5,"Б":.6,"О":1,"РВ":2}.get(c,0)*day
        base=round(kop+1e-6)/100; work=sum({"Я":1,"Я4":.5,"РВ":1}.get(c,0) for c in e["T"].values()); prem=0 if e is gone or work<N/2 else B[e["grade"]][band(e["kpi"])]; p=round(base*prem+1e-6)/100; e.update(base=base,prem=p,gross=round(base+p,2)); tax=int(e["gross"]*.13+.5); e["tax"]=tax; e["net"]=round(e["gross"]-tax-e["ded"],2); R[e["tab"]]=e
    return E,raw,fix,B,norm,R
def l6(d):
    E,raw,fix,B,norm,R=pay(); s1=Sheet("Сотрудники"); s1.put(0,0,"Штат на ноябрь 2026",1,6)
    for c,t in enumerate(("Отдел","Участок","Таб. №","Сотрудник","Разряд","Примечание")): s1.put(2,c,t)
    r=3; last=(None,None)
    for dep in dict.fromkeys(e["dep"] for e in E):
        X=[e for e in E if e["dep"]==dep]; s1.put(r,0,dep,len(X),1)
        for u in dict.fromkeys(e["unit"] for e in X):
            Y=[e for e in X if e["unit"]==u]; s1.put(r,1,u,len(Y),1)
            for e in Y: s1.row(r,[e["tab"] if e["tab"]%2 else str(e["tab"]),e["name"],e["grade"],f"уволен {e['fired']}.11.2026, премия не положена" if e.get("fired") else None],2); r+=1
    s1.row(r,["999","Стажёр (архив)","C","строка для примера, не считать"],2); s1.hr.add(r)
    s2=Sheet("Табель"); s2.put(0,0,"Таб. №",2,1); s2.put(0,1,"Ноябрь 2026",1,30); s2.row(1,list(range(1,31)),1); s2.put(0,31,"Отработано (формула старая, не использовать)",2,1)
    for i,e in enumerate(random.Random(3).sample(E,len(E))):
        s2.put(i+2,0,e["tab"]); s2.row(i+2,[raw[e["tab"]][x] or None for x in range(1,31)],1); s2.put(i+2,31,(f'COUNTIF(B{i+3}:AE{i+3},"Я*")',sum(v.startswith("Я") for v in raw[e["tab"]].values())))
    s3=Sheet("Оклады"); s3.row(0,["Таб. №","Действует с","Оклад, ₽"]); L=[]
    for e in E: L.append((e["tab"],(D.date(2026,1,1)-D.date(1899,12,30)).days,e["old"])); e["from"] and L.append((e["tab"],f"{e['from']:02}.11.2026",e["new"]))
    for e in E[:4]: L.append((e["tab"],"01.12.2026",e["old"]+50000)); L.append((e["tab"],"01.02.2025",e["old"]-9000))
    [s3.row(i+1,x) for i,x in enumerate(random.Random(4).sample(L,len(L)))]
    s4=Sheet("Премия"); s4.put(0,0,"Разряд",2,1); s4.put(0,1,"Выполнение плана, %",1,4); s4.row(1,["до 80","от 80 до 95","от 95 до 110 вкл.","выше 110"],1); [s4.row(i+2,[g,*[x/100 for x in v]]) for i,(g,v) in enumerate(B.items())]; s4.row(7,["Таб. №","Выполнение плана"]); [s4.row(8+i,[e["tab"],f"{e['kpi']}%" if i%3==0 else e["kpi"]/100]) for i,e in enumerate(E)]
    s5=Sheet("Удержания"); s5.row(0,["Таб. №","За что","Сумма, ₽"]); x=1
    for e in E:
        if e["ded"]: k=e["ded"]//2; s5.row(x,[e["tab"],"форма",k]); s5.row(x+1,[e["tab"],"обеды",f"{e['ded']-k:,}".replace(","," ")]); x+=2
    s5.put(x,1,"Итого"); s5.put(x,2,("SUM(#REF!)","#REF!"))
    s6=Sheet("Исправления"); s6.row(0,["Таб. №","День","Верный код"]); [s6.row(i+1,x) for i,x in enumerate(fix)]
    s7=Sheet("Правила"); T=["Норма: рабочие дни ноября 2026 с понедельника по пятницу, кроме праздника 4 ноября. Дневная ставка = оклад, действующий в этот день, делённый на норму.","Коды табеля: Я полный день; Я4 полдня; Б больничный, 60 % ставки; О отпуск, полная ставка; П прогул, 0; РВ работа в выходной, двойная ставка; В выходной, 0; пусто: не работает.","Сначала применить лист «Исправления».","Премия = процент из таблицы × начислено по табелю. Нет премии у уволенных и у тех, кто отработал меньше половины нормы (Я и РВ это день, Я4 полдня; больничный и отпуск не в счёт).","Начислено по табелю и премия округляются до копеек, половина вверх.","НДФЛ 13 % от суммы начисленного и премии, до целых рублей, половина вверх.","К выдаче = начислено + премия − НДФЛ − удержания.","Скрытые строки не считать."]; [s7.put(i,0,t) for i,t in enumerate(T)]
    os.makedirs(d,exist_ok=True); save(d+"/ведомость.xlsx",[s1,s2,s3,s4,s5,s6,s7])
def c6(d,o):
    E,*_,R=pay(); g=rj(d); g=g if isinstance(g,dict) else {}; P={str(x.get("tab")):x for x in g.get("employees",[]) if isinstance(x,dict)}; k=[("сотрудников столько, сколько нужно",len(P)==len(E))]
    k+=[(f"{e['tab']}: {t}",near(P.get(str(e["tab"]),{}).get(f),e[f])) for f,t in(("base","начислено"),("prem","премия"),("net","к выдаче")) for e in E]
    q=g.get("departments"); q=q if isinstance(q,dict) else {}; return k+[(f"итог: {x}",near(q.get(x),round(sum(e["net"] for e in E if e["dep"]==x),2),.02)) for x in dict.fromkeys(e["dep"] for e in E)]
S["table6"]=dict(setup=l6,check=c6,limit=1800,turns=150,prompt='Рассчитай зарплату за ноябрь по книге «ведомость.xlsx». Порядок расчёта на листе «Правила». Сохрани result.json: {"employees":[{"tab":табельный номер,"base":начислено по табелю,"prem":премия,"net":к выдаче}],"departments":{"название отдела":сумма к выдаче}}, суммы в рублях с копейками. Проверь расчёт вторым способом. Исходный файл не меняй.')
# ---------- уровень 7
ART=["Выручка","Себестоимость","Зарплата","Аренда","Реклама"]; QS=["I","II","III","IV"]; BR=["Казань","Омск","Тбилиси","Алматы","Пермь","Ереван","Томск","Самара"]; CUR={"Тбилиси":"GEL","Алматы":"KZT","Ереван":"AMD"}; FX={"GEL":[33,34,35,34],"KZT":[.18,.19,.2,.18],"AMD":[.24,.25,.23,.24]}
def grp(seed=707):
    r=random.Random(seed); V={}
    for b in BR:
        k={"GEL":30,"KZT":.2,"AMD":.25}.get(CUR.get(b),1)
        for a in ART:
            for q in range(4): V[b,a,q]=int(r.randint(*{"Выручка":(400,1500),"Себестоимость":(150,600),"Зарплата":(80,300),"Аренда":(20,90),"Реклама":(5,60)}[a])*1000/k/1000)*1000
    raw=dict(V); fix=[]
    for b,a,q in r.sample([k for k in V if k[0] not in("Казань",)],5): V[b,a,q]=raw[b,a,q]+r.choice([-1,1])*r.randint(2,9)*1000; fix.append((b,a,q,V[b,a,q]))
    IC=[(r.choice(BR[:2]+BR[4:5]),r.choice(BR[6:]),q,r.randint(10,80)*1000) for q in(0,1,1,2,3)]
    rub={k:v*(FX[CUR[k[0]]][k[2]] if k[0] in CUR else 1) for k,v in V.items()}; T={(a,q):round(sum(rub[b,a,q] for b in BR)-(sum(x[3] for x in IC if x[2]==q) if a in("Выручка","Себестоимость") else 0),2) for a in ART for q in range(4)}
    bad={}
    for k in r.sample(sorted(T),4): bad[k]=r.choice([-1,1])*r.randint(15,95)*1000
    return V,raw,fix,IC,T,bad
def l7(d):
    V,raw,fix,IC,T,bad=grp(); r=random.Random(9); Z=[]; m=lambda q,k:QS[q]+" кв."
    def flat(b,k=1,order=range(5),top=0,qs=range(4),unit="₽"):   # статьи в строках
        s=Sheet(b); s.put(0,0,f"Филиал {b}, 2026 год, {unit}"); s.row(2+top,["Статья",*[m(q,0) for q in qs]]); [s.row(3+top+i,[ART[a],*[raw[b,ART[a],q]/k if raw[b,ART[a],q]%k else raw[b,ART[a],q]//k for q in qs]]) for i,a in enumerate(order)]; return s
    Z.append(flat("Казань"))
    Z.append(flat("Омск",1000,[2,0,4,1,3],2,[3,2,1,0],"тыс. ₽"))           # другой порядок и тысячи
    s=Sheet("Тбилиси"); s.put(0,0,"Филиал Тбилиси, лари (GEL)"); s.row(2,["Квартал",*ART]); [s.row(3+q,[QS[q],*[raw["Тбилиси",a,q] for a in ART]]) for q in range(4)]; Z.append(s)   # транспонирована
    s=Sheet("Алматы"); s.put(0,0,"Филиал Алматы, тенге (KZT)"); s.put(1,0,"Статья",2,1)   # помесячно, шапка в два этажа
    for q in range(4): s.put(1,1+q*3,QS[q]+" квартал",1,3); s.row(2,[f"{q*3+i+1:02}.2026" for i in range(3)],1+q*3)
    for i,a in enumerate(ART):
        s.put(3+i,0,a)
        for q in range(4): v=raw["Алматы",a,q]; x=v//3000*1000; s.row(3+i,[x,x-1000,v-2*x+1000],1+q*3)
    Z.append(s)
    s=Sheet("Пермь"); s.put(0,0,"Филиал Пермь, ₽"); R=2; s.row(2,["Группа","Статья","Период","Сумма"])   # длинный список, текстом, с повторами строк-подытогов
    for q in range(4):
        for i,a in enumerate(ART): R+=1; s.row(R,["Доходы" if i==0 else "Расходы",a,f"Q{q+1} 2026",f"{raw['Пермь',a,q]:,}".replace(","," ")+",00"])
        R+=1; s.row(R,[None,"Итого расходы",f"Q{q+1} 2026",sum(raw["Пермь",a,q] for a in ART[1:])])
    Z.append(s)
    s=Sheet("Ереван"); s.put(0,0,"Филиал Ереван, тыс. драмов (AMD), нарастающим итогом с начала года"); s.row(2,["Статья","3 мес.","6 мес.","9 мес.","12 мес."]); [s.row(3+i,[a,*[sum(raw["Ереван",a,z] for z in range(q+1))/1000 for q in range(4)]]) for i,a in enumerate(ART)]; Z.append(s)
    s=Sheet("Томск"); s.put(0,0,"Филиал Томск, ₽. Расходы показаны со знаком минус"); s.put(2,0,"Статья",2,1); s.put(2,1,"1-е полугодие",1,2); s.put(2,3,"2-е полугодие",1,2); s.row(3,["I","II","III","IV"],1); [s.row(4+i,[a,*[raw["Томск",a,q]*(-1 if i else 1) for q in range(4)]]) for i,a in enumerate(ART)]; s.row(9,["Прибыль",*[(f"SUM({col(1+q)}5:{col(1+q)}9)",raw["Томск","Выручка",q]-sum(raw["Томск",a,q] for a in ART[1:])) for q in range(4)]]); Z.append(s)
    s=Sheet("Самара"); s.put(0,0,"Филиал Самара, ₽. Две точки"); s.row(2,["Точка","Статья",*[QS[q] for q in range(4)]])   # две точки и скрытая старая версия
    for p in range(2):
        s.put(3+p*5,0,["Центр","Вокзал"][p],5,1)
        for i,a in enumerate(ART): s.row(3+p*5+i,[a,*[(raw["Самара",a,q]//5000*2000 if p==0 else raw["Самара",a,q]-raw["Самара",a,q]//5000*2000) for q in range(4)]],1)
    s.row(13,["Центр (старая версия)","Выручка",*[r.randrange(100,900)*1000 for _ in range(4)]]); s.hr.add(13); Z.append(s)
    s=Sheet("Курсы"); s.put(0,0,"Средний курс квартала, ₽ за единицу"); s.row(1,["Валюта",*QS]); [s.row(2+i,[c,*v]) for i,(c,v) in enumerate(FX.items())]; Z.append(s)
    s=Sheet("Внутри группы"); s.put(0,0,"Продажи между филиалами, ₽. Продавец показал выручку, покупатель себестоимость"); s.row(1,["Продавец","Покупатель","Квартал","Сумма"]); [s.row(2+i,[a,b,QS[q],v]) for i,(a,b,q,v) in enumerate(IC)]; Z.append(s)
    s=Sheet("Правки"); s.put(0,0,"Правки после сдачи отчётов. Сумма целиком заменяет прежнюю, в основных единицах валюты филиала (не в тысячах)"); s.row(1,["Филиал","Статья","Квартал","Верная сумма"]); [s.row(2+i,[b,a,QS[q],v]) for i,(b,a,q,v) in enumerate(fix)]; Z.append(s)
    s=Sheet("Отчёт офиса"); s.put(0,0,"Свод группы, ₽. Составлен вручную"); s.row(2,["Статья",*QS]); [s.row(3+i,[a,*[round(T[a,q]+bad.get((a,q),0),2) for q in range(4)]]) for i,a in enumerate(ART)]; Z.append(s)
    x=Sheet("Казань (черновик)",hidden=True); x.row(0,["Статья",*QS]); [x.row(1+i,[a,*[r.randrange(50,900)*1000 for _ in range(4)]]) for i,a in enumerate(ART)]; Z.insert(3,x)
    os.makedirs(d,exist_ok=True); save(d+"/группа.xlsx",Z); open(d+"/ПРАВИЛА.md","w",encoding="utf-8").write("# Свод группы за 2026 год\n\n1. Собрать пять статей по кварталам со всех восьми листов филиалов. Листы устроены по-разному: единицы, валюта и устройство указаны в заголовке листа.\n2. Применить лист «Правки».\n3. Перевести в рубли по курсу квартала.\n4. Исключить продажи внутри группы из выручки и из себестоимости того же квартала.\n5. Все статьи в своде положительные. Скрытые строки и листы не считать.\n6. Сверить с листом «Отчёт офиса»: в нём есть ошибки.\n")
def cells(p):
    """значения и формулы первого листа готовой книги; нужны только числа"""
    import xml.etree.ElementTree as X
    N="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"
    with zipfile.ZipFile(p) as z:
        F=0; V=[]
        for n in z.namelist():
            if n.startswith("xl/worksheets/sheet"):
                for c in X.fromstring(z.read(n)).iter(N+"c"):
                    F+=c.find(N+"f") is not None; v=c.find(N+"v")
                    if v is not None and c.get("t") in(None,"n"):
                        try: V.append(float(v.text))
                        except (TypeError,ValueError): pass
        return F,V
def c7(d,o):
    V,raw,fix,IC,T,bad=grp(); g=rj(d); g=g if isinstance(g,dict) else {}; t=g.get("total"); t=t if isinstance(t,dict) else {}
    def at(a,q): v=t.get(a); return v[q] if isinstance(v,list) and len(v)==4 else None
    k=[(f"{a}, {QS[q]} кв.",near(at(a,q),T[a,q],.02)) for a in ART for q in range(4)]; e=g.get("errors"); e=e if isinstance(e,list) else []
    got={(x.get("article"),x.get("quarter")):x.get("difference") for x in e if isinstance(x,dict)}; k+=[(f"ошибка офиса: {a}, {QS[q]}",near(got.get((a,QS[q])),v,.02)) for (a,q),v in bad.items()]+[("лишних ошибок нет",bool(got) and set(got)<={(a,QS[q]) for a,q in bad})]
    try: F,W=cells(d+"/свод.xlsx"); k+=[("свод.xlsx: формулы",F>=5),("свод.xlsx: верные числа",sum(any(near(w,v,.02) for w in W) for v in T.values())>=20)]
    except Exception: k+=[("свод.xlsx: формулы",False),("свод.xlsx: верные числа",False)]
    return k
S["table7"]=dict(setup=l7,check=c7,limit=2700,turns=200,prompt='Собери годовой свод группы по книге «группа.xlsx» и правилам из ПРАВИЛА.md. Сохрани:\n1. result.json: {"total":{"Выручка":[I,II,III,IV],"Себестоимость":[...],"Зарплата":[...],"Аренда":[...],"Реклама":[...]},"errors":[{"article":"статья","quarter":"I|II|III|IV","difference":на сколько число офиса больше верного, со знаком}]}, суммы в рублях с копейками;\n2. свод.xlsx: таблица свода, где есть строка прибыли и итог за год, посчитанные формулами Excel, а у самих 20 чисел свода сохранены значения.\nИсходный файл не меняй. Перепроверь каждый филиал отдельно.')
