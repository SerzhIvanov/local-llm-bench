"""Собирает книги Excel и файлы к ним для уровней 6 и 7: python engine/tools/workbook.py. Нужен xlsxwriter.
Готовые файлы лежат в репозитории, при обычном запуске тестов ничего не собирается."""
import os,sys
H=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path[:0]=[H,H+"/workbook"]; sys.dont_write_bytecode=True
from recalc import F,Err,let
FM={"t":dict(bold=True,font_size=14),"h":dict(bold=True,bg_color="#E8EDE4",border=1,border_color="#C9D2C2",text_wrap=True,valign="vcenter"),"m":dict(bold=True,bg_color="#E8EDE4",border=1,border_color="#C9D2C2",num_format="mmm yy",align="center"),"dh":dict(bold=True,bg_color="#E8EDE4",num_format="dd.mm.yyyy",align="center"),"d":dict(num_format="dd.mm.yyyy"),"n":dict(num_format="#,##0;[Red]-#,##0"),"n2":dict(num_format="#,##0.00"),"n4":dict(num_format="0.0000"),"p":dict(num_format="0.0%"),"i":dict(num_format="#,##0",font_color="#1F4FBF"),"i2":dict(num_format="#,##0.00",font_color="#1F4FBF"),"i4":dict(num_format="0.0000",font_color="#1F4FBF"),"s":dict(num_format="#,##0;[Red]-#,##0",bold=True,top=1),"x":dict(bold=True)}
def save(W,path):
    import xlsxwriter,datetime
    b=W.book().calc(); w=xlsxwriter.Workbook(path,{"strings_to_numbers":False,"strings_to_formulas":False,"strings_to_urls":False}); w.set_properties({"created":datetime.datetime(2026,12,1),"author":"Бухгалтерия"}); f={k:w.add_format({"font_name":"Arial","font_size":10,**v}) for k,v in FM.items()}; f[None]=w.add_format({"font_name":"Arial","font_size":10}); red=w.add_format({"font_color":"#B3261E","bg_color":"#FBE4E1"}); ok=w.add_format({"font_color":"#2E6B34","bg_color":"#E3F1E1"}); X={s.n:w.add_worksheet(s.n) for s in W.S}
    for s in W.S:
        x=X[s.n]; x.hide_gridlines(2)
        for c,k in s.w.items(): x.set_column(c-1,c-1,k)
        for (r,c),v in sorted(s.c.items()):
            g=f[s.f.get((r,c))]
            if (r,c) in s.link: x.write_url(r-1,c-1,"internal:'"+s.link[r,c]+"'!A1",string=v)
            elif isinstance(v,F): z=b.val[s.n][r,c]; x.write_formula(r-1,c-1,"="+v.t,g,str(z) if isinstance(z,Err) else ("TRUE" if z else "FALSE") if isinstance(z,bool) else z)
            elif isinstance(v,str): x.write_string(r-1,c-1,v,g)
            else: x.write_number(r-1,c-1,v,g)
        for r1,c1,r2,c2 in s.m: v=s.c[r1,c1]; x.merge_range(r1-1,c1-1,r2-1,c2-1,"",f["dh"]); x.write_formula(r1-1,c1-1,"="+v.t,f["dh"],b.val[s.n][r1,c1])
        for a,o in s.val: x.data_validation(a,o)
        for a,k in s.cond:
            if k=="neg": x.conditional_format(a,dict(type="cell",criteria="<",value=0,format=red))
            elif k=="bar": x.conditional_format(a,dict(type="data_bar",bar_color="#9DC3A0",data_bar_2010=False))
            elif k=="scale": x.conditional_format(a,dict(type="3_color_scale",min_color="#F2B8B2",mid_color="#FFFFFF",max_color="#A9D3AC"))
            else: x.conditional_format(a,dict(type="cell",criteria="==",value='"ОШИБКА"',format=red)); x.conditional_format(a,dict(type="cell",criteria="==",value='"ОК"',format=ok))
        for (r,c),t in s.note.items(): x.write_comment(r-1,c-1,t,dict(author="Бухгалтерия"))
        for r in s.hide: x.set_row(r-1,None,None,dict(hidden=True))
        for a,z in s.out:
            for r in range(a,z+1): x.set_row(r-1,None,None,dict(level=1))
        if s.freeze: x.freeze_panes(*s.freeze)
        if s.filt: x.autofilter(s.filt)
        for n,t in W.tables.items():
            if t[0]==s.n: x.add_table(t[1]-1,t[2]-1,t[3]-1,t[4]-1,dict(name=n,columns=[dict(header=h,format=f["d"] if h=="Открыта" else f[None]) for h in t[5]],style="Table Style Light 11"))
        for a,k,t,Z in s.chart:
            c=w.add_chart(dict(type=k)); [c.add_series(dict(name=n,categories=[q,r1-1,c1-1,r2-1,c2-1],values=[q,r3-1,c3-1,r4-1,c4-1])) for n,q,r1,c1,r2,c2,r3,c3,r4,c4 in Z]; c.set_title(dict(name=t)); c.set_legend(dict(position="bottom") if len(Z)>1 else dict(none=True)); x.insert_chart(a,c,dict(x_scale=1.3,y_scale=1.1))
        if s.state=="hidden": x.hide()
        if s.state=="veryHidden": x.very_hidden()
    for k,v in W.names.items(): w.define_name(k,"="+v)
    w.close(); return b
# ---------- уровень 6: 16 поломок
def breakage(W):
    """[(лист, ячейки, что сломано)] и правка самой книги; верное содержимое возвращается вторым"""
    import re
    from recalc import a1
    L=[]; good={}
    def cells(a):
        p=a.split(":"); (r1,c1),(r2,c2)=a1(p[0]),a1(p[-1]); return [(r,c) for r in range(r1,r2+1) for c in range(c1,c2+1)]
    def brk(s,a,why,f):
        x=W[s]
        for k in cells(a): v=x.c[k]; n=f(v.t if isinstance(v,F) else v,*k); assert n!=v,(s,a); good.setdefault(s+"!"+a,{})[let(k[1])+str(k[0])]="="+v.t if isinstance(v,F) else v; x.c[k]=F(n[1:]) if isinstance(n,str) and n.startswith("=") else n
        L.append((s,a,why))
    def sub(a,b): 
        def f(t,r,c): n=t.replace(a,b); assert n!=t,(t,a); return "="+n
        return f
    b=W.book().calc(); act=next(r for r in range(5,61) if W["Активы"].c.get((r,2))=="Тестомес"); who=[r for r in range(5,121) if W["Персонал"].c.get((r,3))=="T05"][3]; rc=next(r for r in range(5,W.last+1) if W["Рецепты"].c[r,1]=="P031" and W["Рецепты"].c[r,5]=="г")
    brk("Петроградка","J14","число вместо формулы",lambda t,r,c:round(b.val["Петроградка"][14,10]*.87,2))
    brk("Баумана","G19","короткий диапазон: маркетинг не вошёл в расходы",sub("G18","G17"))
    brk("Себестоимость","C23:N23","съехала строка: взят соседний товар",sub("$A23","$A24"))
    brk("Продажи","J9000:J9399","цена всегда из первого периода",lambda t,r,c:"="+t.replace(f'MATCH(B{r},цн_Периоды,1)&"|"','"1|"'))
    brk("ДДС","H15","неверный знак: погашение кредита прибавляется",sub("-Кредит","Кредит"))
    brk("Руставели","K18:M18","лари сложены с рублями без курса",lambda t,r,c:f"=ROUND({let(c)}29,2)")
    brk("ОПиУ","K12","двойной счёт: оклады офиса уже в итоге",lambda t,r,c:"="+t+"+Центр!K5")
    brk("Баланс","F7","битая ссылка",sub("ДДС!F12","#REF!"))
    brk("План","G8","число записано текстом",lambda v,r,c:str(v))
    brk("Отчёт","B15","среднее рентабельностей вместо общей",lambda t,r,c:"=AVERAGE('Свод точек'!H5:H12)")
    brk("Персонал","K30:V41","сценарий не действует на оклады",sub("*к_ФОТ",""))
    brk("Персонал",f"C{who}","кириллическая Т в коде точки",lambda v,r,c:v.replace("T","Т"))
    brk("Активы",f"G{act}:R{act}","амортизация с месяца покупки, а не со следующего",lambda t,r,c:"="+t.replace(">=1",">=0").replace(f"<=$F{r}",f"<$F{r}"))
    V=b.val; m=max(range(4,15),key=lambda c:abs(V["ОПиУ"][17,c]*.25-V["Налоги"][9,c])); assert abs(V["ОПиУ"][17,m]*.25-V["Налоги"][9,m])>50000
    brk("Налоги",let(m)+"9","налог от прибыли месяца, а не нарастающим итогом",lambda t,r,c:f"=ROUND(ОПиУ!{let(c)}17*Налог_прибыль,2)")
    brk("Невский 24","L13","взносы от окладов другой точки",sub("L12","Таганка!L12"))
    k="пр_Канал"; v=W.names[k]; good["имя!"+k]={k:v}; W.names[k]=re.sub(r"\$(\d+)",lambda m:"$"+str(int(m[1])-1),v); L.append(("имя",k,"диапазон сдвинут на строку вверх"))
    return L,good
# ---------- уровень 7: грязные выгрузки за декабрь
ALIAS={"T01":["Арбат","Арбат 12","касса 1 Арбат"],"T02":["Таганка","Таганская","касса 2 Таганка"],"T03":["Невский","Невский пр. 24","касса 3 СПб"],"T04":["Петроградка","Петроградская сторона","касса 4 СПб"],"T05":["Баумана","ул. Баумана","Казань-1"],"T06":["Кремлёвская","Кремлевская","Казань-2"],"T07":["Руставели","Rustaveli","Тбилиси"],"T08":["Абая","Абая 10","Алматы"],"T09":["Приморская","Сочи","касса 9 Сочи"]}
CHAN={"зал":["зал","в зале","навынос","hall","takeaway"],"доставка":["доставка","delivery","курьер"],"опт":["опт"]}
def december(company,d):
    """раскладывает чистый декабрь по четырём файлам и добавляет мусор, который надо отсеять"""
    import csv,datetime as D,io,json,xlsxwriter
    from recalc import day
    r=company.Dice(99); rows=company.december_clean(True); G={c:n for c,n,_ in company.goods()}; cnt=dict(повторы=0,отмены=0,тест=0,ноябрь=0); os.makedirs(d,exist_ok=True); CUR={p[0]:p[3] for p in company.POINTS+[company.NEWP]}
    def mess(t): return r.w([(t,70),(t.upper(),8),(t.lower(),8),(" "+t+" ",7),(t.replace("ё","е"),7)])
    nov=lambda:iso0(company,r.i(26,30)); pos=lambda q:abs(q)
    # касса России
    L=[]; n=48000; num=0
    for t in [t for t in rows if t[3]!="опт" and CUR[t[1]]=="RUB"]:
        if num>=r.i(1,4) or num==0: n+=1; num=1
        else: num+=1
        q=pos(t[4]); L.append([f"К-{n}",num,t[0],r.pick(ALIAS[t[1]]),G[t[2]],r.pick(CHAN[t[3]][:3] if t[3]=="зал" else ["доставка","курьер"]),q,t[5],"возврат" if t[4]<0 else "продажа","проведён"])
    for _ in range(46): x=list(r.pick(L)); n+=1; x[0]=f"К-{n}"; x[1]=1; x[9]="отменён"; x[6]=r.i(5,80); L.append(x); cnt["отмены"]+=1
    for _ in range(21): x=list(r.pick(L)); n+=1; x[0]=f"К-{n}"; x[1]=1; x[3]="ТЕСТ"; x[6]=r.i(100,999); x[9]="проведён"; L.append(x); cnt["тест"]+=1
    for _ in range(38): x=list(r.pick(L)); n+=1; x[0]=f"К-{n}"; x[1]=1; x[2]=nov(); x[3]="Арбат"; x[9]="проведён"; L.append(x); cnt["ноябрь"]+=1
    L.sort(key=lambda x:(x[2],x[0],x[1]))
    for i in sorted({r.i(50,len(L)-1) for _ in range(64)},reverse=True): L.insert(min(len(L),i+r.i(1,40)),list(L[i])); cnt["повторы"]+=L[i][9]=="проведён" and L[i][3]!="ТЕСТ" and day(L[i][2]).month==12
    s=io.StringIO(); w=csv.writer(s,delimiter=";",lineterminator="\r\n"); w.writerow(["Чек","Строка","Дата и время","Касса","Товар","Канал","Кол-во","Скидка, %","Тип","Статус"])
    for x in L: z=day(x[2]); w.writerow([x[0],x[1],f"{z:%d.%m.%Y} {r.i(8,21):02}:{r.i(0,59):02}",mess(x[3]),mess(x[4]),x[5],f"{x[6]},0" if r.r.random()<.3 else x[6],"" if not x[7] else f"{x[7]*100:.0f}"+("%" if r.r.random()<.3 else ""),x[8],x[9]])
    open(d+"/касса_россия.csv","w",encoding="cp1251",newline="").write(s.getvalue())
    # Тбилиси
    J=[]; n=900
    for t in [t for t in rows if t[1]=="T07" and t[3]!="опт"]:
        k=(t[0],t[4]<0)
        if not J or J[-1]["_"]!=k or len(J[-1]["lines"])>=r.i(1,4): n+=1; J.append({"_":k,"id":f"TB-{n}","time":f"{day(t[0])}T{r.i(8,21):02}:{r.i(0,59):02}:00+04:00","refund":t[4]<0,"void":False,"lines":[]})
        J[-1]["lines"].append({"sku":t[2],"qty":abs(t[4]),"discount":t[5],"channel":r.pick(["hall","takeaway"] if t[3]=="зал" else ["delivery"])})
    for i in range(9): x=json.loads(json.dumps(r.pick(J))); x["id"]=f"TB-{2000+i}"; x["void"]=True; J.insert(r.i(0,len(J)),x); cnt["отмены"]+=len(x["lines"])
    for i in range(7): x=json.loads(json.dumps(r.pick([j for j in J if not j["void"]]))); J.insert(r.i(0,len(J)),x); cnt["повторы"]+=len(x["lines"])
    for i in range(5): J.insert(0,{"id":f"TB-{880+i}","time":f"2026-11-{26+i}T12:0{i}:00+04:00","refund":False,"void":False,"lines":[{"sku":f"P0{r.i(10,59)}","qty":r.i(5,40),"discount":0,"channel":"hall"}]}); cnt["ноябрь"]+=1
    for x in J: x.pop("_",None)
    json.dump({"branch":"Rustaveli","currency":"GEL","receipts":J},open(d+"/tbilisi.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
    # Алматы
    L=[]; n=7000
    for t in [t for t in rows if t[1]=="T08" and t[3]!="опт"]: n+=1; z=day(t[0]); L.append([f"A{n}",1,f"{z:%m/%d/%Y}",t[2][1:],r.pick(["в зале","навынос"] if t[3]=="зал" else ["доставка","курьер"]),f"{abs(t[4])}.00" if r.r.random()<.2 else abs(t[4]),f"{t[5]*100:.0f}%","возврат" if t[4]<0 else "продажа","ок"])
    for i in range(11): x=list(r.pick(L)); x[0]=f"A{8000+i}"; x[8]="отменён"; L.insert(r.i(0,len(L)),x); cnt["отмены"]+=1
    for i in range(12): x=list(r.pick([x for x in L if x[8]=="ок"])); L.insert(r.i(0,len(L)),x); cnt["повторы"]+=1
    for i in range(8): L.insert(i,[f"A{6900+i}",1,f"11/{26+i%5}/2026",f"{r.i(1,60):03}","в зале",r.i(5,60),"0%","продажа","ок"]); cnt["ноябрь"]+=1
    open(d+"/almaty.tsv","w",encoding="utf-8",newline="").write("\n".join("\t".join(map(str,x)) for x in [["receipt","line","date","item","channel","qty","discount","type","status"],*L])+"\n")
    # опт
    w=xlsxwriter.Workbook(d+"/опт.xlsx"); w.set_properties({"created":D.datetime(2026,12,31)}); h=w.add_format({"bold":True,"bg_color":"#E8EDE4"}); b=w.add_format({"bold":True}); x=w.add_worksheet("Накладные"); x.set_column(0,0,34); x.write(0,0,"Оптовые накладные, декабрь 2026",b); R=2; n=310; I=[]
    for t in [t for t in rows if t[3]=="опт"]:
        if I and I[-1][1:3]==[t[0],t[1]] and len(I[-1][3])<4: I[-1][3].append(t)
        else: n+=1; I.append([n,t[0],t[1],[t],""])
    for i in range(6): z=r.pick(I); n+=1; I.append([n,z[1],z[2],z[3],"аннулирована"]); cnt["отмены"]+=len(z[3])
    for i in range(5): z=r.pick([z for z in I if not z[4]]); I.append(list(z)); cnt["повторы"]+=len(z[3])
    n+=1; I.append([n,nov(),"T02",[(0,"T02","P004","опт",120,.15)],""]); cnt["ноябрь"]+=1
    for n,dd,p,T,st in I:
        x.merge_range(R,0,R,3,f"Накладная № {n} от {day(dd):%d.%m.%Y}, точка: {mess(r.pick(ALIAS[p]))}"+(f" ({st})" if st else ""),h); x.write_row(R+1,0,["Товар","Кол-во","Скидка, %","Примечание"],b); R+=2; s=0
        for t in T: q=abs(t[4]); x.write(R,0,mess(G[t[2]])); x.write(R,1,f"{q} шт" if r.r.random()<.15 else q); x.write(R,2,round(t[5]*100)); s+=q; R+=1
        x.write(R,0,"Итого",b); x.write(R,1,s,b); R+=2
    y=w.add_worksheet("Ноябрь (архив)"); y.write_row(0,0,["Накладная № 290 от 12.11.2026, точка: Арбат"]); y.write_row(1,0,["Багет",400,15]); y.hide(); w.close()
    o=[["что","как в выгрузке","код"]]+[["точка",a,k] for k,A in ALIAS.items() for a in A]+[["канал",a,k] for k,A in CHAN.items() for a in A]+[["товар",v,k] for k,v in G.items()]; open(d+"/соответствия.csv","w",encoding="utf-8",newline="").write("\n".join(";".join(x) for x in o)+"\n")
    return len(rows),cnt
def iso0(c,d): return c.iso(f"2026-11-{d:02}")
KEYS={"ОПиУ":"C5:O20","ДДС":"C5:N19","Баланс":"B5:N17","Свод точек":"D5:L28","Приморская":"C5:S23","Факторный анализ":"B5:J11","Отчёт":"B4:D32","Налоги":"C5:N11"}
VAR={"база":{},"сценарий 2":{"Параметры!B4":2},"сценарий 4":{"Параметры!B4":4},"другие цены и взносы":{"Цены!L8":777,"Параметры!B19":.34,"Курсы!N6":41.5},"другой штат и план":{"Персонал!E6":151000,"Аренда!C13":410000,"План!N13":2600000,"Сырьё!P5":99}}
def expected(company,skipped,n):
    from recalc import a1,area
    b=company.build(plus=True).book(); O={}
    for v,ch in VAR.items():
        keep={}
        for k,x in ch.items(): s,r,c,_,_=area(k); keep[s,r,c]=b.cells[s][r,c]; b.cells[s][r,c]=x
        b.reset(); b.calc(); O[v]={s:{let(c)+str(r):(round(z,6) if isinstance(z,float) else z) for r in range(a1(a.split(":")[0])[0],a1(a.split(":")[1])[0]+1) for c in range(a1(a.split(":")[0])[1],a1(a.split(":")[1])[1]+1) for z in [b.get(s,r,c)] if z is not None} for s,a in KEYS.items()}
        if v=="база": q=b.val; best=max(range(5,11),key=lambda r:q["Факторный анализ"][r,9]); A=dict(rows_added=n,net_profit=q["ОПиУ"][19,15],t09_december_revenue=q["Приморская"][8,14],price_effect_leader=b.cells["Факторный анализ"][best,1],class_a_goods=sum(q["Товары"][r,10]=="A" for r in range(5,65)))
        if v=="сценарий 4": q=b.val; m=min(range(3,15),key=lambda c:q["ДДС"][19,c]); w=min(range(5,14),key=lambda r:q["Свод точек"][r,7]); A.update(net_profit_shock=q["ОПиУ"][19,15],min_cash_shock=q["ДДС"][19,m],min_cash_month_shock=m-2,worst_point_shock=b.cells["Свод точек"][w,1])
        for (s,r,c),x in keep.items(): b.cells[s][r,c]=x
    Q={}
    for (_,p,_,c,q,_) in company.december_clean(True): Q[p+" "+c]=Q.get(p+" "+c,0)+q
    return dict(variants=VAR,values=O,answers={k:round(v,2) if isinstance(v,float) else v for k,v in A.items()},quantity=Q,skipped=skipped)
def main():
    import company,json,shutil
    R=H+"/workbook"; T=os.path.dirname(H)+"/tasks/files"; W=company.build(); L,good=breakage(W); save(W,T+"/table6/модель.xlsx"); json.dump([dict(sheet=s,cells=a,problem=w,right=good[s+"!"+a]) for s,a,w in L],open(R+"/level6-answers.json","w",encoding="utf-8"),ensure_ascii=False,indent=0)
    save(company.build(dec=False),T+"/table7/модель.xlsx"); n,c=december(company,T+"/table7/декабрь"); DP=company.december_prices(); open(T+"/table7/цены_декабрь.csv","w",encoding="utf-8").write("код;RUB;GEL;KZT\n"+"".join(f"{k};{a};{str(b).replace('.',',')};{c}\n" for k,(a,b,c) in DP.items()))
    from recalc import day
    N=company.NEW; p=company.NEWP; dt=lambda v:str(day(v)) if v else None
    json.dump({"код":p[0],"название":p[1],"город":p[2],"валюта":p[3],"открыта":p[4],"площадь":p[5],"лист":p[6],"управляющий":p[7],"персонал":[{"фамилия":e[0],"должность":e[2],"оклад":e[3],"принят":dt(e[5])} for e in N["staff"]],"аренда":{"ставка в месяц":N["rent"][0],"индексация с":dt(N["rent"][1]),"индексация":N["rent"][2],"процент с оборота":N["rent"][3]},"декабрь":{"коммунальные":N["util"],"маркетинг":N["ads"],"план выручки":N["plan"]},"активы":[{"объект":a[0],"куплен":dt(a[2]),"стоимость":a[3],"срок, мес.":a[4]} for a in N["assets"]]},open(T+"/table7/новая_точка.json","w",encoding="utf-8"),ensure_ascii=False,indent=1)
    E=expected(company,c,n); json.dump(E,open(R+"/level7-answers.json","w",encoding="utf-8"),ensure_ascii=False,separators=(",",":")); shutil.copy(T+"/table6/ОПИСАНИЕ.md",T+"/table7/"); [os.makedirs(f"{T}/table{n}/tools",exist_ok=True) or shutil.copy(R+"/recalc.py",f"{T}/table{n}/tools/") for n in(6,7)]; print(len(L),"поломок; декабрь строк",n,c); print(E["answers"])
if __name__=="__main__": main()
