"""Проверка deck.pptx без библиотек: python3 check.py папка"""
import csv,json,math,os,re,sys,zipfile,xml.etree.ElementTree as E
d=sys.argv[1]; I=os.path.join(os.path.dirname(os.path.abspath(__file__)),"inputs"); K=[]; ck=lambda n,v:K.append([n,bool(v)])
A="{http://schemas.openxmlformats.org/drawingml/2006/main}"; P="{http://schemas.openxmlformats.org/presentationml/2006/main}"; C="{http://schemas.openxmlformats.org/drawingml/2006/chart}"; RN="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
R=list(csv.DictReader(open(I+"/sales.csv"))); rev=sum(int(x["revenue"]) for x in R); prof=rev-sum(int(x["costs"]) for x in R); city={}
for x in R: city[x["city"]]=city.get(x["city"],0)+int(x["revenue"])-int(x["costs"])
G=[int(x["score"]) for x in csv.DictReader(open(I+"/survey.csv"))]; om=[int(x["revenue"])-int(x["costs"]) for x in R if x["city"]=="Омск"]
gold=dict(revenue=rev,profit=prof,margin_pct=round(100*prof/rev,1),best_city=max(city,key=city.get),payback_months=3+math.ceil(6400/520),promises_kept=sum([rev>=180000,max(om)>0,(rev-prof)/rev<=.8,sum(G)/len(G)>=4.3]))
try: n=json.load(open(d+"/numbers.json"))
except Exception: n={}
for k,v in gold.items(): ck("число "+k,n.get(k)==v if isinstance(v,str) else isinstance(n.get(k),(int,float)) and abs(n[k]-v)<.051)
try:
    z=zipfile.ZipFile(d+"/deck.pptx"); X=lambda p:E.fromstring(z.read(p)); pr=X("ppt/presentation.xml"); sz=pr.find(P+"sldSz"); W,H=int(sz.get("cx")),int(sz.get("cy"))
    def rel(p):
        q=os.path.dirname(p)+"/_rels/"+os.path.basename(p)+".rels"
        return {r.get("Id"):(r.get("Type").rsplit("/",1)[1],r.get("Target").lstrip("/") if r.get("Target").startswith("/") else os.path.normpath(os.path.dirname(p)+"/"+r.get("Target"))) for r in X(q)} if q in z.namelist() else {}
    pm=rel("ppt/presentation.xml"); S=[pm[s.get(RN+"id")][1] for s in pr.iter(P+"sldId")]
except Exception as e: print("deck.pptx не читается:",repr(e)[:200],file=sys.stderr); S=[]
ck("8–12 слайдов",8<=len(S)<=12); ck("16:9",S and abs(W/H-16/9)<.01); charts=[]; T=[]; small=[]; out=[]; empty=[]; notes=0; txt=[]
for i,s in enumerate(S,1):
    x=X(s); r=rel(s); t=""; alltx=" ".join(q.text or "" for q in x.iter(A+"t")); txt.append(alltx)
    for sp in x.iter(P+"sp"):
        ph=sp.find(f"{P}nvSpPr/{P}nvPr/{P}ph"); tx="".join(q.text or "" for q in sp.iter(A+"t")).strip()
        if ph is not None and ph.get("type") in("title","ctrTitle"): t=tx
        if ph is not None and not tx and ph.get("type") not in("dt","ftr","sldNum","pic"): empty.append(i)
    if not t:   # заголовок обычной надписью: самая верхняя с текстом
        c=[(int(sp.find(f"{P}spPr/{A}xfrm/{A}off").get("y")),"".join(q.text or "" for q in sp.iter(A+"t")).strip()) for sp in x.iter(P+"sp") if sp.find(f"{P}spPr/{A}xfrm/{A}off") is not None]; c=[v for v in sorted(c) if len(v[1])>8]; t=c[0][1] if c else ""
    T.append(t); small+=[(i,int(q.get("sz"))/100) for q in x.iter() if q.tag in(A+"rPr",A+"defRPr",A+"endParaRPr") and q.get("sz") and int(q.get("sz"))<1200]
    tree=x.find(f"{P}cSld/{P}spTree")
    for o in tree:   # только верхний уровень: внутри групп другие координаты
        f=o.find(f"{P}spPr/{A}xfrm") if o.tag!=P+"graphicFrame" else o.find(P+"xfrm"); f=f if f is not None else o.find(f"{P}grpSpPr/{A}xfrm")
        if f is not None and f.find(A+"off") is not None:
            a,b=int(f.find(A+"off").get("x")),int(f.find(A+"off").get("y")); w,h=int(f.find(A+"ext").get("cx")),int(f.find(A+"ext").get("cy")); e=W//100
            words=any((q.text or "").strip() for q in o.iter(A+"t")) or o.tag==P+"graphicFrame"
            if words and (a<-e or b<-e or a+w>W+e or b+h>H+e): out.append(i)
    for k,p in r.values():
        if k=="chart": charts.append((i,X(p)))
        if k=="notesSlide":
            q=X(p); w=" ".join("".join(v.text or "" for v in sp.iter(A+"t")) for sp in q.iter(P+"sp") if (h:=sp.find(f"{P}nvSpPr/{P}nvPr/{P}ph")) is not None and h.get("type")=="body"); notes+=len(w.strip())>=40
ck("заголовок на каждом слайде",S and all(len(t)>5 for t in T)); ck("заголовки разные и содержательные",S and len(set(T))==len(T) and sum(len(t.split())>=4 for t in T[1:])>=.8*(len(T)-1))
val=lambda c:[float(v.text) for q in c.iter(C+"val") for v in q.iter(C+"v") if v.text]; ck("три настоящие диаграммы",sum(bool(val(c)) for _,c in charts)>=3)
def known(v):   # число есть в исходных данных или получается простым сложением
    B={float(x[k]) for x in R for k in("revenue","costs")}|{float(int(x["revenue"])-int(x["costs"])) for x in R}|{float(v) for v in city.values()}|{float(rev),float(prof),float(rev-prof)}
    for key in("quarter","city"):
        for g in {x[key] for x in R}: a=sum(int(x["revenue"]) for x in R if x[key]==g); c=sum(int(x["costs"]) for x in R if x[key]==g); B|={float(a),float(c),float(a-c)}
    return any(abs(v-b*k)<=max(.06,abs(b*k)*.0006) for b in B for k in(1,.001)) 
money=[c for _,c in charts if val(c) and max(map(abs,val(c)))>5 and sum(map(known,val(c)))>=.9*len(val(c))]; ck("хотя бы две диаграммы точно по данным",len(money)>=2)
J=" ".join(txt).replace("\u00a0"," ").replace("\u202f"," "); num=lambda v:any(re.search(p,J) for p in(re.escape(f"{v:,}".replace(","," ")),re.escape(f"{v/1000:.1f}".replace(".",",")),re.escape(f"{v/1000:.1f}"),str(v)))
ck("на слайдах выручка, прибыль, рентабельность",num(rev) and num(prof) and (str(gold["margin_pct"]).replace(".",",") in J or str(gold["margin_pct"]) in J)); ck("слайд с решением: сумма, срок, риск",any(re.search(r"12[ ,.]?8",t) and re.search(rf"\b{gold['payback_months']}\b",t) and re.search("риск|управляющ|аренд",t.lower()) for t in [x.replace("\u00a0"," ") for x in txt]))
ck("заметки к каждому слайду",S and notes>=len(S)); ck("текст не мельче 12",S and not small); ck("ничего не выходит за край",S and not out); ck("нет пустых рамок",S and not empty)
print(dict(мелко=small[:5],за_краем=out[:5],пусто=empty[:5],эталон=gold),file=sys.stderr); print("RES"+json.dumps(K,ensure_ascii=False))
