"""Независимое решение уровней 6 и 7: читает только книги Excel. Проверяет, что задание решаемо и эталон верен. Нужен openpyxl."""
import datetime as D,json,os,re,sys,tempfile
sys.path.insert(0,os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),"suites"))
import openpyxl; from decimal import Decimal as X,ROUND_HALF_UP
import tables_xlsx as T
def num(v): return X(re.sub(r"[^\d.\-]","",str(v).replace(",","."))) if not isinstance(v,(int,float)) else X(str(v))
rnd=lambda x,p=".01":x.quantize(X(p),ROUND_HALF_UP)
def six(d):
    W=openpyxl.load_workbook(d+"/ведомость.xlsx",data_only=True); s=W["Сотрудники"]; E=[]; dep=None
    for r in range(4,s.max_row+1):
        if s.row_dimensions[r].hidden: continue
        dep=s.cell(r,1).value or dep
        if s.cell(r,3).value: E.append((int(s.cell(r,3).value),dep,s.cell(r,5).value,"уволен" in (s.cell(r,6).value or "")))
    s=W["Табель"]; H={int(s.cell(r,1).value):{x:s.cell(r,1+x).value for x in range(1,31)} for r in range(3,s.max_row+1)}
    for t,x,c in W["Исправления"].iter_rows(min_row=2,values_only=True): H[int(t)][int(x)]=c
    P={}
    for t,a,v in W["Оклады"].iter_rows(min_row=2,values_only=True):
        a=D.datetime.strptime(a,"%d.%m.%Y").date() if isinstance(a,str) else a.date() if hasattr(a,"date") else D.date(1899,12,30)+D.timedelta(a); P.setdefault(int(t),[]).append((a,X(v)))
    s=W["Премия"]; B={s.cell(r,1).value:[X(str(s.cell(r,c).value)) for c in range(2,6)] for r in range(3,6)}; K={}
    for r in range(9,s.max_row+1): v=s.cell(r,2).value; K[int(s.cell(r,1).value)]=X(v[:-1]) if isinstance(v,str) else X(str(v))*100
    U={}
    for t,_,v in W["Удержания"].iter_rows(min_row=2,values_only=True):
        if t: U[int(t)]=U.get(int(t),0)+num(v)
    N=sum(D.date(2026,11,x).weekday()<5 and x!=4 for x in range(1,31)); out=[]; dp={}
    for t,dep,g,fired in E:
        s=X(0); w=X(0)
        for x,c in H[t].items():
            day=max((a,v) for a,v in P[t] if a<=D.date(2026,11,x))[1]/N; s+=day*{"Я":X(1),"Я4":X(".5"),"Б":X(".6"),"О":X(1),"РВ":X(2)}.get(c,X(0)); w+={"Я":X(1),"РВ":X(1),"Я4":X(".5")}.get(c,X(0))
        b=rnd(s); k=K[t]; p=X(0) if fired or w<X(N)/2 else rnd(b*B[g][0 if k<80 else 1 if k<95 else 2 if k<=110 else 3]); n=b+p-rnd((b+p)*X(".13"),"1")-U.get(t,0); out.append(dict(tab=t,base=float(b),prem=float(p),net=float(n))); dp[dep]=dp.get(dep,0)+n
    json.dump(dict(employees=out,departments={k:float(v) for k,v in dp.items()}),open(d+"/result.json","w"),ensure_ascii=False)
def seven(d):
    W=openpyxl.load_workbook(d+"/группа.xlsx",data_only=True); A=T.ART; Q=T.QS; V={}; g=lambda s,r,c:W[s].cell(r,c).value
    def rows(s): return [[c.value for c in r] for r in W[s].iter_rows() if not W[s].row_dimensions[r[0].row].hidden]
    for b in("Казань","Омск","Ереван","Томск","Алматы"):
        R=rows(b); k=1000 if "тыс." in R[0][0] else 1
        for r in R:
            if r[0] in A:
                v=[num(x) for x in r[1:] if x is not None]
                if b=="Омск": v=v[::-1]
                if b=="Ереван": v=[v[0],*[v[i]-v[i-1] for i in(1,2,3)]]
                if b=="Алматы": v=[sum(v[i*3:i*3+3]) for i in range(4)]
                for q in range(4): V[b,r[0],q]=abs(v[q])*k
    for r in rows("Тбилиси")[3:]: 
        for i,a in enumerate(A): V["Тбилиси",a,Q.index(r[0])]=num(r[1+i])
    for r in rows("Пермь")[3:]:
        if r[1] in A: V["Пермь",r[1],int(r[2][1])-1]=num(r[3])
    for r in rows("Самара")[3:]:
        if r[1] in A:
            for q in range(4): V["Самара",r[1],q]=V.get(("Самара",r[1],q),0)+num(r[2+q])
    for b,a,q,v in rows("Правки")[2:]: V[b,a,Q.index(q)]=num(v)
    F={r[0]:[num(x) for x in r[1:5]] for r in rows("Курсы")[2:]}; C={"Тбилиси":"GEL","Алматы":"KZT","Ереван":"AMD"}; S={(a,q):sum(v*(F[C[b]][q] if b in C else 1) for (b,x,y),v in V.items() if (x,y)==(a,q)) for a in A for q in range(4)}
    for _,_,q,v in rows("Внутри группы")[2:]: S["Выручка",Q.index(q)]-=num(v); S["Себестоимость",Q.index(q)]-=num(v)
    E=[dict(article=r[0],quarter=Q[q],difference=float(num(r[1+q])-S[r[0],q])) for r in rows("Отчёт офиса")[3:] for q in range(4) if abs(num(r[1+q])-S[r[0],q])>X(".01")]
    json.dump(dict(total={a:[float(S[a,q]) for q in range(4)] for a in A},errors=E),open(d+"/result.json","w"),ensure_ascii=False)
    w=openpyxl.Workbook(); s=w.active; s.append(["Статья",*Q,"Год"]); [s.append([a,*[float(S[a,q]) for q in range(4)],f"=SUM(B{i+2}:E{i+2})"]) for i,a in enumerate(A)]; s.append(["Прибыль",*[f"={c}2-SUM({c}3:{c}6)" for c in "BCDEF"]]); w.save(d+"/свод.xlsx")
bad=0
for name,go in(("table6",six),("table7",seven)):
    with tempfile.TemporaryDirectory() as d: T.S[name]["setup"](d); go(d); k=T.S[name]["check"](d,"")
    f=[a for a,v in k if not v]; bad+=len(f); print(name,f"{len(k)-len(f)}/{len(k)}",f[:12])
sys.exit(bool(bad))
