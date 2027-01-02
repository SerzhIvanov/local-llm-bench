"""Независимое решение уровней 6 и 7: работает только с файлами задания через openpyxl. Проверяет, что задание решаемо, а проверка ловит ошибки.
solve_tables.py [6] [7] [каждая]. Нужен openpyxl."""
import csv,datetime as D,json,os,re,subprocess,sys,tempfile,time,warnings
E=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,E); sys.dont_write_bytecode=True; warnings.filterwarnings("ignore")
import openpyxl; from openpyxl.utils import get_column_letter as L; from openpyxl.formula.translate import Translator
from openpyxl.worksheet.datavalidation import DataValidation
import tables_xlsx as T
from recalc import Book
def six(d,skip=None,cheat=False):
    W=openpyxl.load_workbook(d+"/модель.xlsx"); A=json.load(open(T.B+"/level6-answers.json",encoding="utf-8")); J=[]; done=Book.load(d+"/модель.xlsx") if cheat else None
    for i,x in enumerate(A):
        if i==skip: continue
        for k,v in x["right"].items():
            if x["sheet"]=="имя": W.defined_names[k].attr_text=v
            else: W[x["sheet"]][k]=v
        J.append(dict(sheet=x["sheet"],cells=x["cells"],problem=x["problem"],fix="как у соседей"))
    if cheat: W["Петроградка"]["J14"]=240000
    W.save(d+"/модель.xlsx"); json.dump(J,open(d+"/ошибки.json","w",encoding="utf-8"),ensure_ascii=False)
def seven(d,lazy=False):
    W=openpyxl.load_workbook(d+"/модель.xlsx"); n=lambda s:re.sub(r"\s+"," ",str(s)).strip().casefold().replace("ё","е"); X={(a,n(b)):c for a,b,c in list(csv.reader(open(d+"/декабрь/соответствия.csv",encoding="utf-8"),delimiter=";"))[1:]}; f=lambda v:float(str(v).replace(",",".").replace("%","") or 0); R=[]; seen=set()
    def once(k):
        if lazy: return True
        if k in seen: return False
        seen.add(k); return True
    dec=lambda t:t.year==2026 and t.month==12
    for c,i,t,p,g,ch,q,k,ty,st in list(csv.reader(open(d+"/декабрь/касса_россия.csv",encoding="cp1251"),delimiter=";"))[1:]:
        t=D.datetime.strptime(t[:10],"%d.%m.%Y")
        if st!="проведён" or n(p)=="тест" or not dec(t) or not once((c,i)): continue
        R.append((t,X["точка",n(p)],X["товар",n(g)],X["канал",n(ch)],f(q)*(-1 if ty=="возврат" else 1),f(k)/100))
    for c in json.load(open(d+"/декабрь/tbilisi.json",encoding="utf-8"))["receipts"]:
        t=D.datetime.fromisoformat(c["time"][:10])
        if c["void"] or not dec(t) or not once(c["id"]): continue
        for l in c["lines"]: R.append((t,"T07",l["sku"],X["канал",n(l["channel"])],l["qty"]*(-1 if c["refund"] else 1),l["discount"]))
    for c,i,t,g,ch,q,k,ty,st in list(csv.reader(open(d+"/декабрь/almaty.tsv",encoding="utf-8"),delimiter="\t"))[1:]:
        t=D.datetime.strptime(t,"%m/%d/%Y")
        if st=="ок" and dec(t) and once((c,i)): R.append((t,"T08","P"+g,X["канал",n(ch)],f(q)*(-1 if ty=="возврат" else 1),f(k)/100))
    on=False
    for a,q,k,*_ in openpyxl.load_workbook(d+"/декабрь/опт.xlsx")["Накладные"].iter_rows(values_only=True):
        m=re.match(r"Накладная № (\d+) от (\S+), точка: (.*?)( \(аннулирована\))?$",str(a or ""))
        if m: t=D.datetime.strptime(m[2],"%d.%m.%Y"); on=not m[4] and dec(t) and once("н"+m[1]); p=X["точка",n(m[3])]
        elif on and a and q is not None and a not in("Товар","Итого"): R.append((t,p,X["товар",n(a)],"опт",f(str(q).replace("шт","")),f(k)/100))
    s=W["Продажи"]; e=s.max_row; FM=[s.cell(e,c).value for c in range(8,15)]
    for i,x in enumerate(R):
        r=e+1+i
        for c,v in enumerate((s.cell(e,1).value+1+i,*x),1): s.cell(r,c).value=v
        s.cell(r,2).number_format="dd.mm.yyyy"
        for c,v in enumerate(FM,8): s.cell(r,c).value=re.sub(rf"(?<=[A-Z]){e}\b",str(r),v)
    for k,v in W.defined_names.items():
        if k.startswith("пр_"): v.attr_text=v.attr_text.replace(f"${e}",f"${e+len(R)}")
    s.auto_filter.ref=f"A4:N{e+len(R)}"
    def down(s,a,b,c1,c2):   # формулы строки a в строку b
        for c in range(c1,c2+1):
            v=s.cell(a,c).value
            if isinstance(v,str) and v.startswith("="): s.cell(b,c).value=Translator(v,s.cell(a,c).coordinate).translate_formula(s.cell(b,c).coordinate); s.cell(b,c)._style=s.cell(a,c)._style
    W["Периоды"]["A8"]=4; W["Периоды"]["B8"]=D.datetime(2026,12,1); s=W["Цены"]; P={a:b for a,*b in list(csv.reader(open(d+"/цены_декабрь.csv",encoding="utf-8"),delimiter=";"))[1:]}
    s["L4"]="=INDEX(цн_Периоды,4)"; s.merge_cells("L4:N4")
    for j in range(3): c=12+j; s.cell(5,c).value=["RUB","GEL","KZT"][j]; s.cell(6,c).value=f'=4&"|"&{L(c)}5'
    for r in range(7,67):
        for j in range(3): s.cell(r,12+j).value=f(P[s.cell(r,1).value][j]) if s.cell(r,1).value in P else s.cell(r,9+j).value
    W.defined_names["цн_Периоды"].attr_text="Периоды!$B$5:$B$8"; W.defined_names["цн_Ключи"].attr_text="Цены!$C$6:$N$6"; W.defined_names["цн_Матрица"].attr_text="Цены!$C$7:$N$66"
    Z=json.load(open(d+"/новая_точка.json",encoding="utf-8")); dt=D.datetime.fromisoformat; s=W["Точки"]
    for c,v in enumerate((Z["код"],Z["название"],Z["город"],Z["валюта"],dt(Z["открыта"]),Z["площадь"],Z["лист"],Z["управляющий"]),1): s.cell(13,c).value=v
    t=s.tables["тблТочки"]; t.ref="A4:H13"; t.autoFilter.ref="A4:H13"; s=W["Персонал"]; a=max(r for r in range(5,121) if s.cell(r,1).value)
    for i,x in enumerate(Z["персонал"],1):
        for c,v in((1,s.cell(a,1).value+i),(2,x["фамилия"]),(3,"T09"),(4,x["должность"]),(5,x["оклад"]),(6,"RUB"),(7,dt(x["принят"]))): s.cell(a+i,c).value=v
        down(s,a,a+i,11,23)
    s=W["Аренда"]; A=Z["аренда"]
    for c,v in((1,"T09"),(3,A["ставка в месяц"]),(4,dt(A["индексация с"])),(5,A["индексация"]),(6,A["процент с оборота"])): s.cell(13,c).value=v
    down(s,12,13,1,18); s=W["План"]; s["A13"]="T09"; down(s,12,13,1,15)
    for c in range(3,15): s.cell(13,c).value=Z["декабрь"]["план выручки"] if c==14 else 0
    s=W["Свод точек"]; s["A13"]="T09"; down(s,12,13,1,12); s["A28"]="Сочи" if s["A28"].value is None else s["A28"].value; r=max(r for r in range(24,40) if s.cell(r,1).value); down(s,r-1,r,1,4)
    s=W["Активы"]; a=max(r for r in range(5,61) if s.cell(r,1).value)
    for i,x in enumerate(Z["активы"],1):
        for c,v in((1,s.cell(a,1).value+i),(2,x["объект"]),(3,"T09"),(4,dt(x["куплен"])),(5,x["стоимость"]),(6,x["срок, мес."])): s.cell(a+i,c).value=v
        down(s,a,a+i,7,19)
    N=W.copy_worksheet(W["Таганка"]); N.title="Приморская"; W.move_sheet(N,W.sheetnames.index("Абая 10")-W.sheetnames.index("Приморская")); N["A1"]="Сочи, Приморская: прибыли и убытки, ₽"; N["B2"]="T09"
    for c in range(3,15): N.cell(28,c).value=Z["декабрь"]["коммунальные"] if c==14 else 0; N.cell(29,c).value=Z["декабрь"]["маркетинг"] if c==14 else 0
    s=W["Списки"]; s.cell(max(r for r in range(2,20) if s.cell(r,3).value)+1,3).value="T09"; s=W["Параметры"]; s["F8"]="Шок"
    for r,v in zip(range(9,15),(.72,1.05,1.24,1.35,1.1,1.08)): s.cell(r,6).value=v
    for r in(5,*range(9,15)): s.cell(r,2).value=s.cell(r,2).value.replace(":E",":F")
    s.data_validations.dataValidation=[]; v=DataValidation(type="list",formula1='"1,2,3,4"'); v.add("B4"); s.add_data_validation(v)
    s=W.create_sheet("Факторный анализ",W.sheetnames.index("Отчёт")+1); s["A1"]="Почему изменилась выручка"; [s.cell(4,c,v) for c,v in enumerate(("Категория","Кол-во III","Кол-во IV","Выручка III","Выручка IV","Цена III","Цена IV","Объём","Цена","Изменение"),1)]
    for r,k in enumerate(("Хлеб","Выпечка","Торты","Кофе","Напитки","Кухня"),5):
        q=lambda w,a:f'SUMIFS({w},пр_Категория,$A{r},пр_Месяц,">={a}",пр_Месяц,"<={a+2}")'
        for c,v in enumerate((k,"="+q("пр_Кол",7)+"*к_Спрос","="+q("пр_Кол",10)+"*к_Спрос","="+q("пр_Выручка",7),"="+q("пр_Выручка",10),f"=D{r}/B{r}",f"=E{r}/C{r}",f"=(C{r}-B{r})*F{r}",f"=(G{r}-F{r})*C{r}",f"=E{r}-D{r}"),1): s.cell(r,c).value=v
    s["A11"]="Итого"; [s.cell(11,c,f"=SUM({L(c)}5:{L(c)}10)") for c in(2,3,4,5,8,9,10)]; W.save(d+"/модель.xlsx")
    def see(k):
        b=Book.load(d+"/модель.xlsx"); b.cells["Параметры"][4,2]=k; b.reset(); return b.calc()
    b,z=see(1),see(4); cash=[z.val["ДДС"][19,c] for c in range(3,15)]; w=min(range(5,14),key=lambda r:z.val["Свод точек"][r,7]); o=lambda v:round(v,2)
    json.dump(dict(rows_added=len(R),net_profit=o(b.val["ОПиУ"][19,15]),net_profit_shock=o(z.val["ОПиУ"][19,15]),min_cash_shock=o(min(cash)),min_cash_month_shock=cash.index(min(cash))+1,worst_point_shock=z.cells["Свод точек"][w,1],t09_december_revenue=o(b.val["Приморская"][8,14]),price_effect_leader=b.cells["Факторный анализ"][max(range(5,11),key=lambda r:b.val["Факторный анализ"][r,9]),1],class_a_goods=sum(b.val["Товары"][r,10]=="A" for r in range(5,65))),open(d+"/ответы.json","w"))
def run(name,go,least,calc=True,**k):
    """least: сколько проверок может не пройти, [] — ни одной"""
    with tempfile.TemporaryDirectory() as d:
        t=time.time(); x=T.S[name]; x["setup"](d); go and go(d,**k)
        if calc and go: subprocess.run([sys.executable,d+"/tools/recalc.py",d+"/модель.xlsx"],check=True,capture_output=True)
        K=x["check"](d,""); f=[a for a,v in K if not v]; ok=least(f,K); print("ок  " if ok else "НЕТ ",name,k or ("решение" if go else "ничего не сделано"),f"{len(K)-len(f)}/{len(K)}",f"{time.time()-t:.0f}s",f[:12] if not ok or go and len(f)<8 else ""); return not ok
def one(i): return run("table6",six,lambda f,K:sum(x.startswith("исправлено") for x in f)==1 and any("итог" in x for x in f) and any("назван" in x for x in f),calc=False,skip=i)
if __name__=="__main__":
    w=sys.argv[1:] or ["6","7"]; bad=0
    if "6" in w:
        bad+=run("table6",six,lambda f,K:not f); bad+=run("table6",None,lambda f,K:len([x for x in f if x.startswith("исправлено")])==16); bad+=run("table6",six,lambda f,K:sum(x.startswith("исправлено") for x in f)==1,cheat=True)
    if "каждая" in w:   # по очереди не исправлена одна поломка из 16
        from multiprocessing import Pool
        with Pool(4) as p: bad+=sum(p.map(one,range(16)))
    if "7" in w: bad+=run("table7",seven,lambda f,K:not f); bad+=run("table7",None,lambda f,K:len(f)>len(K)*.8); bad+=run("table7",seven,lambda f,K:len(f)>10,lazy=True)
    sys.exit(bool(bad))
