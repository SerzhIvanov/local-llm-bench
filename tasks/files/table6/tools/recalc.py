"""Пересчёт книги Excel без Excel. Только стандартная библиотека Python.

python tools/recalc.py книга.xlsx                         пересчитать и записать значения в файл, показать ячейки с ошибками
python tools/recalc.py книга.xlsx --show "Лист!A1:F9"      показать значения и формулы, файл не меняется
python tools/recalc.py книга.xlsx --set "Лист!B4=2" --show "Лист!A1:F9"   что будет, если поменять ячейку; файл не меняется

Из кода: from recalc import Book; b=Book.load("книга.xlsx"); b.value("Лист","B4"); b.cells["Лист"][4,2] (строка, столбец); после правок b.reset().
"""
import bisect,calendar,datetime as D,math,os,re,sys,threading,zipfile
import xml.etree.ElementTree as X
from xml.sax.saxutils import escape
NS="{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"; RN="{http://schemas.openxmlformats.org/officeDocument/2006/relationships}"
class Err(str): pass
class Bad(Exception):
    def __init__(s,e): s.e=Err(e)
REF,VAL,NA,DIV,NAME,NUM=("#REF!","#VALUE!","#N/A","#DIV/0!","#NAME?","#NUM!")
class F:
    """Ячейка с формулой: текст без знака равенства."""
    __slots__=("t",)
    def __init__(s,t): s.t=t
    def __eq__(s,o): return isinstance(o,F) and s.t==o.t
    def __repr__(s): return "="+s.t
def col(s):
    n=0
    for ch in s: n=n*26+ord(ch)-64
    return n
def let(n):
    s=""
    while n: n,r=divmod(n-1,26); s=chr(65+r)+s
    return s
def a1(s):
    m=re.fullmatch(r"\$?([A-Z]{1,3})\$?(\d+)",s); return int(m[2]),col(m[1])
EPOCH=D.date(1899,12,30)
def day(n): 
    try: return EPOCH+D.timedelta(int(math.floor(n)))
    except OverflowError: raise Bad(NUM)
def ser(d): return (d-EPOCH).days
def num(v):
    if v is None: return 0
    if isinstance(v,Err): raise Bad(v)
    if isinstance(v,(int,float)): return v+0
    try: return float(v.strip())
    except ValueError: raise Bad(VAL)
def txt(v):
    if v is None: return ""
    if isinstance(v,Err): raise Bad(v)
    if isinstance(v,bool): return "TRUE" if v else "FALSE"
    if isinstance(v,(int,float)): return "%.15g"%v if v!=int(v) or abs(v)>=1e15 else str(int(v))
    return v
def truth(v):
    if isinstance(v,Err): raise Bad(v)
    if isinstance(v,str):
        if v.upper() in("TRUE","FALSE"): return v.upper()=="TRUE"
        raise Bad(VAL)
    return bool(v)
def key(v): return ("b",v) if isinstance(v,bool) else ("n",float(v)) if isinstance(v,(int,float)) else ("s",v.casefold()) if isinstance(v,str) else None
def loose(v):   # СУММЕСЛИ считает «5» и 5 равными
    if isinstance(v,str):
        try: return float(v)
        except ValueError: return v.casefold()
    return ("b",v) if isinstance(v,bool) else v if v is None else float(v)
def order(v): return (0,v) if not isinstance(v,(str,bool)) else (2,v) if isinstance(v,bool) else (1,v.casefold())
class Rng:
    __slots__=("b","s","r1","c1","r2","c2")
    def __init__(s,b,sh,r1,c1,r2,c2): s.b=b; s.s=sh; s.r1=min(r1,r2); s.r2=max(r1,r2); s.c1=min(c1,c2); s.c2=max(c1,c2)
    def one(s): return s.r1==s.r2 and s.c1==s.c2
    def clip(s): return min(s.r2,s.b.size(s.s)[0]),min(s.c2,s.b.size(s.s)[1])
    def rows(s):
        R,C=(s.r2,s.c2) if s.r2<1e5 and s.c2<2e3 else s.clip(); g=s.b.get; return [[g(s.s,r,c) for c in range(s.c1,C+1)] for r in range(s.r1,R+1)]
    def id(s): return s.s,s.r1,s.c1,s.r2,s.c2
    def flat(s):
        k=s.id(); v=s.b.vec.get(k)
        if v is None: v=s.b.vec[k]=[x for r in s.rows() for x in r]
        return v
class Many(list): pass      # объёмная ссылка: Лист1:Лист9!A1
TOK=re.compile(r"""\s*(?:(?P<n>\d+\.?\d*(?:[eE][+-]?\d+)?|\.\d+)|(?P<s>"(?:[^"]|"")*")|(?P<sh>(?:'(?:[^']|'')*'|[\w.]+(?::[\w.]+)?)!)|(?P<r>⟦[^⟧]*⟧)|(?P<e>\#REF!|\#VALUE!|\#N/A|\#DIV/0!|\#NAME\?|\#NUM!|\#NULL!)|(?P<w>\$?[A-Z]{1,3}:\$?[A-Z]{1,3}(?![\w(])|\$?\d+:\$?\d+)|(?P<t>[^\W\d][\w.]*\[(?:[^\[\]]|\[[^\[\]]*\])*\])|(?P<i>[^\W\d][\w.]*|_[\w.]+)|(?P<o><=|>=|<>|[-+*/^&=<>%(),:;{}@]))""")
CELL=re.compile(r"""("(?:[^"]|"")*"|'(?:[^']|'')*'!|\[[^\[\]]*\])|(?<![\w.$])(\$?)([A-Z]{1,3})(\$?)(\d{1,7})(?![\w(.!])""")
NEW=set("XLOOKUP IFS SWITCH MAXIFS MINIFS TEXTJOIN CONCAT IFNA XMATCH".split())
class Parser:
    def __init__(s,b,t):
        s.b=b; s.k=[]; i=0; t=t.strip()
        while i<len(t):
            m=TOK.match(t,i)
            if not m or m.end()==i:
                if not t[i:].strip(): break
                raise SyntaxError("не разобрать: "+t[i:i+20])
            s.k.append((m.lastgroup,m[m.lastgroup])); i=m.end()
        s.p=0
    def peek(s): return s.k[s.p] if s.p<len(s.k) else (None,None)
    def eat(s,v):
        if s.peek()[1]!=v or s.peek()[0]!="o": raise SyntaxError("ожидалось "+v)
        s.p+=1
    def parse(s):
        x=s.expr(0)
        if s.p<len(s.k): raise SyntaxError("лишнее в формуле")
        return x
    L={"=":1,"<>":1,"<":1,">":1,"<=":1,">=":1,"&":2,"+":3,"-":3,"*":4,"/":4,"^":5}
    def expr(s,q):
        a=s.unary()
        while True:
            g,v=s.peek()
            if g!="o" or v not in s.L or s.L[v]<=q: return a
            s.p+=1; a=binary(v,a,s.expr(s.L[v]))
    def unary(s):
        g,v=s.peek()
        if g=="o" and v in "+-@":
            s.p+=1; x=s.unary(); return x if v!="-" else lift(lambda a:-num(a),[x])
        x=s.range()
        while s.peek()==("o","%"): s.p+=1; x=lift(lambda a:num(a)/100,[x])
        return x
    def range(s):
        x=s.atom()
        while s.peek()==("o",":"):
            s.p+=1; y=s.atom(); x=join(x,y)
        return x
    def atom(s):
        g,v=s.peek(); s.p+=1; b=s.b
        if g=="n": n=float(v); n=int(n) if n==int(n) and "." not in v else n; return lambda c:n
        if g=="s": t=v[1:-1].replace('""','"'); return lambda c:t
        if g=="e":
            def er(c): raise Bad(v)
            return er
        if g=="o" and v=="(": x=s.expr(0); s.eat(")"); return x
        if g=="o" and v=="{":
            R=[[]]
            while True:
                x=s.unary()(None); R[-1].append(x); _,d=s.peek(); s.p+=1
                if d=="}": return lambda c:R
                if d==";": R.append([])
        if g=="sh":
            n=v[:-1]; n=n[1:-1].replace("''","'") if n[0]=="'" else n
            if s.peek()[0]=="e": s.p+=1; return bad(REF)
            if ":" in n and n not in b.cells:
                z=n.split(":")
                if any(q not in b.cells for q in z): return bad(REF)
                i,j=sorted(b.order.index(q) for q in z); L=b.order[i:j+1]; p=s.p; X=[]
                for q in L: s.p=p; X.append(s.ref(q))
                if s.peek()==("o",":"):
                    s.p+=1; p=s.p; Y=[]
                    for q in L: s.p=p; Y.append(s.ref(q))
                    X=[join(x,y) for x,y in zip(X,Y)]
                return lambda c:Many(x(c) for x in X)
            if n not in b.cells:
                s.p+=1; return bad(REF)
            return s.ref(n)
        if g in("r","w"): s.p-=1; return s.ref(None)
        if g=="t": return s.table(v)
        if g=="i":
            u=v.upper()
            if s.peek()==("o","("):
                s.p+=1; A=[]
                if s.peek()==("o",")"): s.p+=1
                else:
                    while True:
                        A.append(None if s.peek()[0]=="o" and s.peek()[1] in ",)" else s.expr(0)); _,d=s.peek(); s.p+=1
                        if d==")": break
                        if d!=",": raise SyntaxError("скобки")
                new=u.startswith("_XLFN."); u=u.replace("_XLFN.","").replace("_XLWS.","")
                if u in NEW and not new: b.noprefix.add(u); return bad(NAME)
                if u not in FN: b.unknown.add(u); return bad(NAME)
                f=FN[u]; return f(A) if u in LAZY else (lambda c:f(c,A)) if u in RAW else lift(f,A)
            if u in("TRUE","FALSE"): return lambda c:u=="TRUE"
            def name(c):
                k=("имя",v.casefold()); x=b.idx.get(k)
                if x is None:
                    t=b.names.get(k[1])
                    if t is None: raise Bad(NAME)
                    x=b.compile(t,0,0)(("",0,0))
                    if isinstance(x,Rng): b.idx[k]=x
                return x
            return name
        raise SyntaxError("не разобрать формулу")
    def ref(s,sh):
        g,v=s.peek(); s.p+=1; b=s.b
        if g=="w":
            x,y=v.replace("$","").split(":"); mr,mc=1048576,16384
            return (lambda c:Rng(b,sh or c[0],int(x),1,int(y),mc)) if x.isdigit() else (lambda c:Rng(b,sh or c[0],1,col(x),mr,col(y)))
        if g!="r": raise SyntaxError("ожидалась ссылка")
        r,k=v[1:-1].split(":"); ra,ka=r[0]=="A",k[0]=="A"; r=int(r[1:]); k=int(k[1:])
        def f(c):
            R=r if ra else c[1]+r; K=k if ka else c[2]+k
            if R<1 or K<1: raise Bad(REF)
            return Rng(b,sh or c[0],R,K,R,K)
        return f
    def table(s,v):
        b=s.b; n,q=v.split("[",1); q=q[:-1]; t=b.tables.get(n.casefold())
        if not t: return bad(NAME)
        sh,r1,c1,r2,c2,H=t; P=re.findall(r"\[([^\[\]]*)\]",q) or [q]; this=False; rows=(r1+1,r2); C=[]
        for p in P:
            if p.startswith("@"): this=True; p=p[1:].strip("[]")
            if p in("#This Row",): this=True
            elif p=="#All": rows=(r1,r2)
            elif p=="#Headers": rows=(r1,r1)
            elif p in("#Data",""): pass
            elif p in H: C.append(c1+H.index(p))
            else: return bad(REF)
        C=C or [c1,c2]; return lambda c:Rng(b,sh,c[1] if this else rows[0],C[0],c[1] if this else rows[1],C[-1])
def bad(e):
    def f(c): raise Bad(e)
    return f
def join(x,y):
    def f(c):
        a,b=x(c),y(c)
        if not isinstance(a,Rng) or not isinstance(b,Rng): raise Bad(REF)
        return Rng(a.b,a.s,min(a.r1,b.r1),min(a.c1,b.c1),max(a.r2,b.r2),max(a.c2,b.c2))
    return f
def red(v):   # диапазон из одной ячейки в значение, больше в массив
    if isinstance(v,Rng): return v.b.get(v.s,v.r1,v.c1) if v.r1==v.r2 and v.c1==v.c2 else v.rows()
    if isinstance(v,Many): raise Bad(VAL)
    return v
def sc(v):
    v=red(v); v=v[0][0] if isinstance(v,list) else v
    if isinstance(v,Err): raise Bad(v)
    return v
def broad(f,V):
    R=max(len(v) for v in V if isinstance(v,list)); K=max(len(v[0]) for v in V if isinstance(v,list)); O=[]
    def at(v,r,c):
        if not isinstance(v,list): return v
        r=0 if len(v)==1 else r; 
        if r>=len(v): return Err(NA)
        w=v[r]; c=0 if len(w)==1 else c; return w[c] if c<len(w) else Err(NA)
    for r in range(R):
        L=[]
        for c in range(K):
            try: L.append(f(*(at(v,r,c) for v in V)))
            except Bad as e: L.append(e.e)
        O.append(L)
    return O
def lift(f,A):
    def g(c):
        V=[None if a is None else red(a(c)) for a in A]
        for v in V:
            if isinstance(v,list): return broad(f,V)
        return f(*V)
    return g
def cmp(o,a,b):
    for v in(a,b):
        if isinstance(v,Err): raise Bad(v)
    if a is None: a="" if isinstance(b,str) else False if isinstance(b,bool) else 0
    if b is None: b="" if isinstance(a,str) else False if isinstance(a,bool) else 0
    a,b=order(a),order(b); return a==b if o=="=" else a!=b if o=="<>" else a<b if o=="<" else a>b if o==">" else a<=b if o=="<=" else a>=b
def div(a,b):
    a,b=num(a),num(b)
    if b==0: raise Bad(DIV)
    return a/b
def power(a,b):
    try: v=num(a)**num(b)
    except ZeroDivisionError: raise Bad(DIV)
    except OverflowError: raise Bad(NUM)
    if isinstance(v,complex): raise Bad(NUM)
    return v
def sub(a,b):
    a,b=num(a),num(b); v=a-b; return 0 if v and abs(v)<abs(a)*1e-15 else v
BIN={"+":lambda a,b:num(a)+num(b),"-":sub,"*":lambda a,b:num(a)*num(b),"/":div,"^":power,"&":lambda a,b:txt(a)+txt(b)}
def binary(o,x,y): return lift(BIN[o] if o in BIN else (lambda a,b:cmp(o,a,b)),[x,y])
def vals(c,A):
    """числа из аргументов, как в СУММ: текст в диапазоне пропускается"""
    O=[]
    for a in A:
        if a is None: continue
        v=a(c)
        for w in(v if isinstance(v,Many) else [v]):
            L=w.flat() if isinstance(w,Rng) else [x for r in w for x in r] if isinstance(w,list) else None
            if L is None: O.append(num(w)); continue
            for x in L:
                if isinstance(x,(int,float)) and not isinstance(x,bool): O.append(x)
                elif isinstance(x,Err): raise Bad(x)
    return O
def every(c,A):
    for a in A:
        v=a(c)
        for w in(v if isinstance(v,Many) else [v]): yield from(w.flat() if isinstance(w,Rng) else [x for r in w for x in r] if isinstance(w,list) else [w])
def crit(q):
    """условие СУММЕСЛИ: ("=",ключ) или функция"""
    if isinstance(q,Err): raise Bad(q)
    if q is None: q=0
    if not isinstance(q,str): return loose(q),None
    m=re.match(r"(<=|>=|<>|=|<|>)(.*)",q,re.S); o,t=(m[1],m[2]) if m else ("=",q); k=loose(t)
    if isinstance(k,str) and re.search(r"[*?]",k):
        R=re.compile("".join(".*" if x=="*" else "." if x=="?" else re.escape(x[-1]) for x in re.findall(r"~.|.",k,re.S)),re.S); w=lambda v:isinstance(v,str) and not isinstance(v,Err) and bool(R.fullmatch(v.casefold())); return None,(w if o=="=" else lambda v:not w(v))
    if o=="=": return (None if t=="" else k),None
    if o=="<>": return None,lambda v:loose(v)!=(None if t=="" else k)
    import operator; f={"<":operator.lt,">":operator.gt,"<=":operator.le,">=":operator.ge}[o]
    if isinstance(k,float): return None,lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and f(v,k)
    return None,lambda v:isinstance(v,str) and not isinstance(v,Err) and f(v.casefold(),k)
def pick(P):
    """номера строк, где выполнены все условия; P: [(диапазон, условие)]"""
    if not all(isinstance(r,Rng) for r,_ in P): raise Bad(VAL)
    b=P[0][0].b; n=(P[0][0].r2-P[0][0].r1,P[0][0].c2-P[0][0].c1)
    if any((r.r2-r.r1,r.c2-r.c1)!=n for r,_ in P): raise Bad(VAL)
    E=[];L=[]
    for r,q in P: k,f=crit(q); (L if f else E).append((r,f or k))
    if E:
        i=tuple(r.id() for r,_ in E); T=b.idx.get(i)
        if T is None:
            T={}; V=[[loose(v) for v in r.flat()] for r,_ in E]
            for j,t in enumerate(zip(*V)): T.setdefault(t,[]).append(j)
            b.idx[i]=T
        S=T.get(tuple(k for _,k in E),())
    else: S=range(len(P[0][0].flat()))
    for r,f in L: v=r.flat(); S=[j for j in S if f(v[j])]
    return S
def like(r,to):  # диапазон суммы той же формы, что и условие
    return Rng(r.b,r.s,r.r1,r.c1,r.r1+to.r2-to.r1,r.c1+to.c2-to.c1)
def take(S,V):
    O=[]
    for j in S:
        x=V[j]
        if isinstance(x,Err): raise Bad(x)
        if isinstance(x,(int,float)) and not isinstance(x,bool): O.append(x)
    return O
def manycrit(f):   # условие может быть массивом: СУММПРОИЗВ(СЧЁТЕСЛИ(A:A;B1:B9))
    def g(c,A):
        V=[a(c) for a in A]; n={"SUMIF":1,"COUNTIF":1,"AVERAGEIF":1}[f.n]; q=red(V[n])
        return [[f(V[:n]+[x]+V[n+1:]) for x in r] for r in q] if isinstance(q,list) else f(V[:n]+[q]+V[n+1:])
    return g
def mk(n):
    def d(f): f.n=n; return f
    return d
@mk("SUMIF")
def sumif(V): S=pick([(V[0],V[1])]); return sum(take(S,(like(V[2],V[0]) if len(V)>2 else V[0]).flat()))
@mk("COUNTIF")
def countif(V): return len(pick([(V[0],V[1])]))
@mk("AVERAGEIF")
def averageif(V): L=take(pick([(V[0],V[1])]),(like(V[2],V[0]) if len(V)>2 else V[0]).flat()); return avg(L)
def pairs(c,A): return [(A[i](c),red(A[i+1](c))) for i in range(0,len(A),2)]
def ifs(f):
    def g(c,A):
        v=A[0](c); P=pairs(c,A[1:])
        if not isinstance(v,Rng) or (v.r2-v.r1,v.c2-v.c1)!=(P[0][0].r2-P[0][0].r1,P[0][0].c2-P[0][0].c1): raise Bad(VAL)
        Q=[q for _,q in P if isinstance(q,list)]
        if Q: return broad(lambda *z:f(take(pick([(r,y) for (r,_),y in zip(P,z)]),v.flat())),[q for _,q in P])
        return f(take(pick(P),v.flat()))
    return g
def avg(L):
    if not L: raise Bad(DIV)
    return sum(L)/len(L)
def line(v):
    """вектор для поиска и его ключ для запоминания"""
    if isinstance(v,Rng):
        if v.r2>=1e5 or v.c2>=2e3: R,C=v.clip(); v=Rng(v.b,v.s,v.r1,v.c1,max(R,v.r1),max(C,v.c1))
        return v.flat(),v
    v=red(v); return ([x for r in v for x in r] if isinstance(v,list) else [v]),None
def find(q,v,t):
    if isinstance(q,Err): raise Bad(q)
    L,r=line(v); q=0 if q is None else q
    if t==0:
        if isinstance(q,str) and re.search(r"[*?]",q):
            f=crit(q)[1]; return next((i for i,x in enumerate(L) if f(x)),None)
        if r is None: k=key(q); return next((i for i,x in enumerate(L) if key(x)==k),None)
        T=r.b.idx.get(("m",r.id()))
        if T is None:
            T={}
            for i,x in enumerate(L): T.setdefault(key(x),i)
            r.b.idx["m",r.id()]=T
        return T.get(key(q))
    k=key(q); lo,hi,best=0,len(L)-1,None      # двоичный поиск, как в Excel
    while lo<=hi:
        m=(lo+hi)//2; j=m
        while j<=hi and (key(L[j]) is None or key(L[j])[0]!=k[0]): j+=1
        if j>hi: hi=m-1; continue
        x=key(L[j])
        if (x<=k if t>0 else x>=k): best=j; lo=j+1
        else: hi=m-1
    return best
def lift1(c,a,f):
    q=red(a(c)); return [[f(x) for x in r] for r in q] if isinstance(q,list) else f(q)
def match(c,A):
    v=A[1](c); t=num(sc(A[2](c))) if len(A)>2 and A[2] else 1
    def f(q):
        i=find(q,v,t)
        if i is None: raise Bad(NA)
        return i+1
    return lift1(c,A[0],f)
def index(c,A):
    v=A[0](c); r=int(num(sc(A[1](c)))) if A[1] else 0; k=int(num(sc(A[2](c)))) if len(A)>2 and A[2] else None
    if isinstance(v,Rng):
        h,w=v.r2-v.r1+1,v.c2-v.c1+1
        if k is None: r,k=(0,r) if h==1 and w>1 else (r,0 if w>1 else 1)
        if r<0 or k<0 or r>h or k>w: raise Bad(REF)
        return Rng(v.b,v.s,v.r1+r-1 if r else v.r1,v.c1+k-1 if k else v.c1,v.r1+r-1 if r else v.r2,v.c1+k-1 if k else v.c2)
    v=red(v); v=v if isinstance(v,list) else [[v]]
    if k is None: r,k=(1,r) if len(v)==1 else (r,1)
    try: return v[r-1][k-1]
    except IndexError: raise Bad(REF)
def vlook(h):
    def g(c,A):
        v=A[1](c); n=int(num(sc(A[2](c)))); t=1 if len(A)<4 or A[3] is None or truth(sc(A[3](c))) else 0
        if not isinstance(v,Rng): raise Bad(VAL)
        if n<1 or n>(v.r2-v.r1 if h else v.c2-v.c1)+1: raise Bad(REF)
        L=Rng(v.b,v.s,v.r1,v.c1,v.r1,v.c2) if h else Rng(v.b,v.s,v.r1,v.c1,v.r2,v.c1)
        def f(q):
            i=find(q,L,t)
            if i is None: raise Bad(NA)
            return v.b.get(v.s,*((v.r1+n-1,v.c1+i) if h else (v.r1+i,v.c1+n-1)))
        return lift1(c,A[0],f)
    return g
def xlook(c,A):
    L=A[1](c); R=A[2](c); t=int(num(sc(A[4](c)))) if len(A)>4 and A[4] else 0
    def f(q):
        i=find(q,L,0)
        if i is None and t: i=find(q,L,1 if t==-1 else -1)
        if i is None:
            if len(A)>3 and A[3]: return sc(A[3](c))
            raise Bad(NA)
        return line(R)[0][i]
    return lift1(c,A[0],f)
def look(c,A):
    i=find(sc(A[0](c)),A[1](c),1)
    if i is None: raise Bad(NA)
    return line(A[2](c) if len(A)>2 else A[1](c))[0][i]
def offset(c,A):
    v=A[0](c); g=lambda i,d:int(num(sc(A[i](c)))) if len(A)>i and A[i] else d
    if not isinstance(v,Rng): raise Bad(VAL)
    r,k=v.r1+g(1,0),v.c1+g(2,0); h,w=g(3,v.r2-v.r1+1),g(4,v.c2-v.c1+1)
    if r<1 or k<1 or not h or not w: raise Bad(REF)
    return Rng(v.b,v.s,r,k,r+h-(1 if h>0 else -1),k+w-(1 if w>0 else -1))
def sumproduct(c,A):
    V=[red(a(c)) for a in A]; V=[v if isinstance(v,list) else [[v]] for v in V]
    if any((len(v),len(v[0]))!=(len(V[0]),len(V[0][0])) for v in V): raise Bad(VAL)
    t=0
    for R in zip(*V):
        for x in zip(*R):
            p=1
            for y in x:
                if isinstance(y,Err): raise Bad(y)
                p*=y if isinstance(y,(int,float)) and not isinstance(y,bool) else 0
            t+=p
    return t
def rnd(x,n=0,w=0):
    x=num(x); n=int(num(n)); k=10.0**n; y=abs(x)*k; y=float("%.15g"%y); y=math.floor(y+.5) if w==0 else math.ceil(y) if w>0 else math.floor(y); y=y/k; return math.copysign(y,x) if y else 0
def nth(big):
    def f(c,A):
        L=sorted(vals(c,A[:1]),reverse=big)
        def g(k):
            k=int(num(k))
            if not 1<=k<=len(L): raise Bad(NUM)
            return L[k-1]
        return lift1(c,A[1],g)
    return f
def rank(c,A):
    L=vals(c,[A[1]]); up=len(A)>2 and A[2] and num(sc(A[2](c)))
    def f(q):
        q=num(q)
        if q not in L: raise Bad(NA)
        return 1+sum(x<q if up else x>q for x in L)
    return lift1(c,A[0],f)
def L_if(A):
    def f(c):
        q=red(A[0](c))
        if isinstance(q,list):
            a=red(A[1](c)) if A[1] else 0; b=red(A[2](c)) if len(A)>2 and A[2] else False; return broad(lambda q,a,b:a if truth(q) else b,[q,a,b])
        if truth(q): return A[1](c) if A[1] else 0
        return (A[2](c) if A[2] else 0) if len(A)>2 else False
    return f
def L_iferror(na):
    def m(A):
        def f(c):
            try:
                v=red(A[0](c))
                if isinstance(v,list): d=red(A[1](c)) if A[1] else ""; return broad(lambda x,y:y if isinstance(x,Err) and (not na or x==NA) else x,[v,d])
                if isinstance(v,Err): raise Bad(v)
                return v
            except Bad as e:
                if na and e.e!=NA: raise
                return A[1](c) if A[1] else ""
        return f
    return m
def L_choose(A):
    def f(c):
        i=int(num(sc(A[0](c))))
        if not 1<=i<len(A): raise Bad(VAL)
        return A[i](c)
    return f
def L_ifs(A):
    def f(c):
        for i in range(0,len(A)-1,2):
            if truth(sc(A[i](c))): return A[i+1](c)
        raise Bad(NA)
    return f
def L_switch(A):
    def f(c):
        q=sc(A[0](c)); i=1
        while i+1<len(A):
            if cmp("=",q,sc(A[i](c))): return A[i+1](c)
            i+=2
        if i<len(A): return A[i](c)
        raise Bad(NA)
    return f
def logic(f):
    def g(c,A):
        L=[truth(v) for v in every(c,A) if v is not None and not (isinstance(v,str) and not isinstance(v,Err))]
        if not L: raise Bad(VAL)
        return f(L)
    return g
def isw(f):
    def g(c,A):
        try: v=red(A[0](c))
        except Bad as e: v=e.e
        return [[f(x) for x in r] for r in v] if isinstance(v,list) else f(v)
    return g
def months(d,n):
    d=day(num(d)); m=d.month-1+int(num(n)); y=d.year+m//12; return y,m%12+1,d.day
def edate(d,n): y,m,k=months(d,n); return ser(D.date(y,m,min(k,calendar.monthrange(y,m)[1])))
def eomonth(d,n): y,m,_=months(d,n); return ser(D.date(y,m,calendar.monthrange(y,m)[1]))
def date(y,m,d): y,m,d=int(num(y)),int(num(m))-1,int(num(d)); return ser(D.date(y+m//12,m%12+1,1))+d-1
def datevalue(t):
    for f in("%d.%m.%Y","%Y-%m-%d","%d.%m.%y"):
        try: return ser(D.datetime.strptime(txt(t).strip(),f).date())
        except ValueError: pass
    raise Bad(VAL)
def text(v,f):
    f=txt(f); g=f.lower().replace("д","d").replace("м","m").replace("г","y")
    if re.search("[dmy]",g):
        d=day(num(v)); M="январь февраль март апрель май июнь июль август сентябрь октябрь ноябрь декабрь".split()
        return re.sub("yyyy|yy|mmmm|mmm|mm|m|dd|d",lambda x:{"yyyy":f"{d.year}","yy":f"{d.year%100:02}","mmmm":M[d.month-1],"mmm":M[d.month-1][:3],"mm":f"{d.month:02}","m":str(d.month),"dd":f"{d.day:02}","d":str(d.day)}[x[0]],g)
    v=num(v); p="%" in f; n=len((re.search(r"\.([0#]+)",f) or [0,""])[1]); v=rnd(v*(100 if p else 1),n); s=f"{v:,.{n}f}" if re.search(r"#[, ]##0",f) else f"{v:.{n}f}"; z=re.match(r"0+",f); s=s.zfill(len(z[0])) if z and not n else s
    return s.replace(","," " if "# ##0" in f else ",")+("%" if p else "")
def pmt(r,n,pv,fv=0,t=0):
    r,n,pv,fv=num(r),num(n),num(pv),num(fv)
    if not n: raise Bad(NUM)
    return -(pv+fv)/n if not r else -(pv*(1+r)**n+fv)*r/((1+r)**n-1)/(1+r*num(t))
def ipmt(r,k,n,pv,fv=0,t=0):
    P=pmt(r,n,pv,fv,t); r,k=num(r),num(k); return -(num(pv)*(1+r)**(k-1)+P*((1+r)**(k-1)-1)/r if r else 0)*r
def npv(c,A): r=num(sc(A[0](c))); return sum(v/(1+r)**(i+1) for i,v in enumerate(vals(c,A[1:])))
def irr(c,A):
    V=vals(c,A[:1]); f=lambda r:sum(v/(1+r)**i for i,v in enumerate(V)); a,b=-.99,10.
    if f(a)*f(b)>0: raise Bad(NUM)
    for _ in range(200):
        m=(a+b)/2
        if f(a)*f(m)<=0: b=m
        else: a=m
    return (a+b)/2
def subtotal(c,A):
    n=int(num(sc(A[0](c))))%100; L=vals(c,A[1:]); return {1:lambda:avg(L),2:lambda:len(L),3:lambda:sum(v is not None for v in every(c,A[1:])),4:lambda:max(L or [0]),5:lambda:min(L or [0]),9:lambda:sum(L)}[n]()
def indirect(c,A):
    t=txt(sc(A[0](c))).strip(); v=c[3] if len(c)>3 else None
    try: x=Parser.b.compile(t,c[1],c[2])(c)
    except SyntaxError: raise Bad(REF)
    if not isinstance(x,Rng): raise Bad(REF)
    return x
def finds(cs):
    def f(a,b,n=1):
        a,b=txt(a),txt(b); i=b.find(a,int(num(n))-1) if cs else b.casefold().find(a.casefold(),int(num(n))-1)
        if i<0: raise Bad(VAL)
        return i+1
    return f
def where(what):
    def g(c,A):
        if not A: return c[1 if what=="r" else 2]
        v=A[0](c); a,b=(v.r1,v.r2) if what=="r" else (v.c1,v.c2)
        return a if a==b else [[i] for i in range(a,b+1)] if what=="r" else [list(range(a,b+1))]
    return g
def dims(h): return lambda c,A:(lambda v:(v.r2-v.r1+1 if h else v.c2-v.c1+1) if isinstance(v,Rng) else len(v) if h else len(v[0]))(A[0](c))
def substitute(s,a,b,n=None):
    s,a,b=txt(s),txt(a),txt(b)
    if n is None: return s.replace(a,b) if a else s
    P=s.split(a); n=int(num(n)); return s if n>=len(P) else a.join(P[:n])+b+a.join(P[n:])
def ceil(x,k=1,w=1): x,k=num(x),num(k); return 0 if not k else (math.ceil if w>0 else math.floor)(float("%.15g"%(x/k)))*k
def mod(a,b):
    a,b=num(a),num(b)
    if b==0: raise Bad(DIV)
    return a-b*math.floor(a/b)
def sqrt(a):
    if num(a)<0: raise Bad(NUM)
    return math.sqrt(num(a))
def na(): raise Bad(NA)
def today(): return ser(D.date(2027,1,11))
def textjoin(c,A):
    d=txt(sc(A[0](c))); e=truth(sc(A[1](c))); return d.join(txt(v) for v in every(c,A[2:]) if not e or txt(v)!="")
def med(L):
    if not L: raise Bad(NUM)
    L=sorted(L); n=len(L); return L[n//2] if n%2 else (L[n//2-1]+L[n//2])/2
def std(L):
    if len(L)<2: raise Bad(DIV)
    m=sum(L)/len(L); return math.sqrt(sum((x-m)**2 for x in L)/(len(L)-1))
LAZY=dict(IF=L_if,IFERROR=L_iferror(False),IFNA=L_iferror(True),CHOOSE=L_choose,IFS=L_ifs,SWITCH=L_switch)
RAW=dict(SUM=lambda c,A:math.fsum(vals(c,A)),AVERAGE=lambda c,A:avg(vals(c,A)),MIN=lambda c,A:min(vals(c,A) or [0]),MAX=lambda c,A:max(vals(c,A) or [0]),COUNT=lambda c,A:sum(isinstance(v,(int,float)) and not isinstance(v,bool) for v in every(c,A)),COUNTA=lambda c,A:sum(v is not None for v in every(c,A)),COUNTBLANK=lambda c,A:sum(v is None or v=="" for v in every(c,A)),
 PRODUCT=lambda c,A:math.prod(vals(c,A)),MEDIAN=lambda c,A:med(vals(c,A)),STDEV=lambda c,A:std(vals(c,A)),SUMIF=manycrit(sumif),COUNTIF=manycrit(countif),AVERAGEIF=manycrit(averageif),SUMIFS=ifs(sum),AVERAGEIFS=ifs(avg),MAXIFS=ifs(lambda L:max(L or [0])),MINIFS=ifs(lambda L:min(L or [0])),COUNTIFS=lambda c,A:(lambda P:broad(lambda *z:len(pick([(r,y) for (r,_),y in zip(P,z)])),[q for _,q in P]) if any(isinstance(q,list) for _,q in P) else len(pick(P)))(pairs(c,A)),
 SUMPRODUCT=sumproduct,MATCH=match,INDEX=index,VLOOKUP=vlook(0),HLOOKUP=vlook(1),XLOOKUP=xlook,LOOKUP=look,OFFSET=offset,INDIRECT=indirect,LARGE=nth(True),SMALL=nth(False),RANK=rank,AND=logic(all),OR=logic(any),ISERROR=isw(lambda v:isinstance(v,Err)),ISERR=isw(lambda v:isinstance(v,Err) and v!=NA),ISNA=isw(lambda v:isinstance(v,Err) and v==NA),ISNUMBER=isw(lambda v:isinstance(v,(int,float)) and not isinstance(v,bool)),ISTEXT=isw(lambda v:isinstance(v,str) and not isinstance(v,Err)),ISBLANK=isw(lambda v:v is None),ISLOGICAL=isw(lambda v:isinstance(v,bool)),
 ROW=where("r"),COLUMN=where("c"),ROWS=dims(1),COLUMNS=dims(0),NPV=npv,IRR=irr,SUBTOTAL=subtotal,TEXTJOIN=textjoin,CONCAT=lambda c,A:"".join(txt(v) for v in every(c,A)))
RAW["RANK.EQ"]=rank; RAW["STDEV.S"]=RAW["STDEV"]
ONE=dict(ROUND=lambda x,n=0:rnd(x,n),ROUNDUP=lambda x,n=0:rnd(x,n,1),ROUNDDOWN=lambda x,n=0:rnd(x,n,-1),TRUNC=lambda x,n=0:rnd(x,n,-1),INT=lambda x:math.floor(num(x)),ABS=lambda x:abs(num(x)),SIGN=lambda x:(num(x)>0)-(num(x)<0),MOD=mod,POWER=power,SQRT=sqrt,EXP=lambda x:math.exp(num(x)),LN=lambda x:math.log(num(x)),CEILING=ceil,FLOOR=lambda x,k=1:ceil(x,k,-1),NOT=lambda x:not truth(x),PI=lambda:math.pi,NA=na,TODAY=today,NOW=today,
 DATE=date,YEAR=lambda d:day(num(d)).year,MONTH=lambda d:day(num(d)).month,DAY=lambda d:day(num(d)).day,WEEKDAY=lambda d,t=1:(day(num(d)).weekday()+(1 if num(t)==1 else 0))%7+1,EDATE=edate,EOMONTH=eomonth,DATEVALUE=datevalue,DAYS=lambda a,b:num(a)-num(b),TEXT=text,VALUE=lambda v:num(txt(v).replace(" ","").replace("\u00a0","").replace(",",".")),N=lambda v:v if isinstance(v,(int,float)) else 0,T=lambda v:v if isinstance(v,str) else "",LEFT=lambda s,n=1:txt(s)[:int(num(n))],RIGHT=lambda s,n=1:txt(s)[-int(num(n)):] if num(n) else "",MID=lambda s,a,n:txt(s)[int(num(a))-1:int(num(a))-1+int(num(n))],LEN=lambda s:len(txt(s)),TRIM=lambda s:" ".join(txt(s).split(" ")).strip() if "  " not in txt(s) else re.sub(" +"," ",txt(s)).strip(" "),UPPER=lambda s:txt(s).upper(),LOWER=lambda s:txt(s).lower(),PROPER=lambda s:txt(s).title(),SUBSTITUTE=substitute,FIND=finds(True),SEARCH=finds(False),CONCATENATE=lambda *a:"".join(map(txt,a)),REPT=lambda s,n:txt(s)*int(num(n)),EXACT=lambda a,b:txt(a)==txt(b),CHAR=lambda n:chr(int(num(n))),PMT=pmt,IPMT=ipmt,PPMT=lambda r,k,n,pv,fv=0,t=0:pmt(r,n,pv,fv,t)-ipmt(r,k,n,pv,fv,t))
FN={**LAZY,**RAW,**ONE}
ZERO=object(); BUSY=object()
class Book:
    def __init__(s): s.order=[]; s.cells={}; s.names={}; s.tables={}; s.state={}; s.path=None; s.files={}; s.comp={}; s.reset()
    def reset(s): s.val={n:{} for n in s.cells}; s.vec={}; s.idx={}; s._size={}; s.unknown=set(); s.noprefix=set(); s.comp={}; s.broken={}
    def size(s,n):
        if n not in s._size: C=s.cells[n]; s._size[n]=(max((r for r,_ in C),default=1),max((c for _,c in C),default=1))
        return s._size[n]
    def compile(s,t,r,c):
        def g(m): return m[0] if m[1] is not None else f"⟦{'A'+m[5] if m[4] else 'R'+str(int(m[5])-r)}:{'A'+str(col(m[3])) if m[2] else 'R'+str(col(m[3])-c)}⟧"
        k=CELL.sub(g,t); f=s.comp.get(k)
        if f is None:
            try: f=Parser(s,k).parse()
            except (SyntaxError,IndexError,RecursionError) as e: s.broken[t]=str(e); f=bad(NAME)
            s.comp[k]=f
        return f
    def get(s,n,r,c):
        v=s.cells[n].get((r,c))
        if v.__class__ is not F: return v
        V=s.val[n]; x=V.get((r,c),ZERO)
        if x is BUSY: raise Bad("#CIRC!")
        if x is not ZERO: return x
        V[r,c]=BUSY
        try:
            x=red(s.compile(v.t,r,c)((n,r,c))); x=x[0][0] if isinstance(x,list) else x; x=0 if x is None else x
            if isinstance(x,float) and (x!=x or abs(x)==math.inf): x=Err(NUM)
        except Bad as e: x=e.e
        except (TypeError,AttributeError,IndexError): x=Err(VAL)
        except (ValueError,OverflowError): x=Err(NUM)
        V[r,c]=x; return x
    def value(s,n,a): r,c=a1(a); return s.run(lambda:s.get(n,r,c))
    def run(s,f):
        """длинные цепочки формул считаются в потоке с большим стеком"""
        O=[]; Parser.b=s
        def g():
            try: O.append((1,f()))
            except BaseException as e: O.append((0,e))
        old=sys.getrecursionlimit(); sys.setrecursionlimit(200000); z=threading.stack_size(512*1024*1024)
        try: t=threading.Thread(target=g); t.start(); t.join()
        finally: threading.stack_size(z); sys.setrecursionlimit(old)
        if O[0][0]: return O[0][1]
        raise O[0][1]
    def calc(s):
        def f():
            for n in s.order:
                for (r,c),v in s.cells[n].items():
                    if v.__class__ is F: s.get(n,r,c)
        s.run(f); return s
    def errors(s): return [(n,let(c)+str(r),v) for n in s.order for (r,c),v in s.val[n].items() if isinstance(v,Err)]
    @classmethod
    def load(k,p):
        s=k(); s.path=p
        with zipfile.ZipFile(p) as z:
            L=set(z.namelist()); rd=lambda n:X.fromstring(z.read(n)); rel=lambda n:{e.get("Id"):(e.get("Target"),e.get("Type","")) for e in rd(n)} if n in L else {}
            full=lambda b,t:t[1:] if t.startswith("/") else os.path.normpath(os.path.join(b,t)).replace("\\","/")
            W=rd("xl/workbook.xml"); R=rel("xl/_rels/workbook.xml.rels"); SS=[]
            if "xl/sharedStrings.xml" in L: SS=["".join(t.text or "" for q in e for t in([q] if q.tag==NS+"t" else q.iter(NS+"t") if q.tag==NS+"r" else [])) for e in rd("xl/sharedStrings.xml")]
            for e in W.iter(NS+"sheet"):
                n=e.get("name"); f=full("xl",R[e.get(RN+"id")][0])
                if f not in L or "worksheet" not in f: continue
                s.order.append(n); s.state[n]=e.get("state") or "visible"; s.files[n]=f; C=s.cells[n]={}; sh={}; root=rd(f); nr=0
                for row in root.iter(NS+"row"):
                    nr=int(row.get("r") or nr+1); nc=0
                    for c in row:
                        a=c.get("r"); r,q=a1(a) if a else (nr,nc+1); nc=q; t=c.get("t"); fx=v=None
                        for u in c:
                            if u.tag==NS+"f": fx=u
                            elif u.tag==NS+"v": v=u.text
                            elif u.tag==NS+"is": v="".join(w.text or "" for w in u.iter(NS+"t"))
                        if fx is not None:
                            y=fx.text or ""; i=fx.get("si")
                            if fx.get("t")=="shared":
                                if y: sh[i]=(r,q,y)
                                else: y=shift(sh[i][2],r-sh[i][0],q-sh[i][1])
                            C[r,q]=F(y)
                        elif v is not None: C[r,q]=SS[int(v)] if t=="s" else v if t in("str","inlineStr") else v=="1" if t=="b" else Err(v) if t=="e" else iso(v) if t=="d" else float(v) if "." in v or "E" in v or "e" in v else int(v)
                for i,(t,y) in rel(os.path.dirname(f)+"/_rels/"+os.path.basename(f)+".rels").items():
                    if y.endswith("/table"):
                        t=rd(full(os.path.dirname(f),t)); a,b=(t.get("ref")+":"+t.get("ref")).split(":")[:2]; s.tables[(t.get("displayName") or t.get("name")).casefold()]=(n,*a1(a),*a1(b),[q.get("name").replace("_x000a_","\n") for q in t.iter(NS+"tableColumn")])
            for e in W.iter(NS+"definedName"):
                if e.get("localSheetId") is None: s.names[e.get("name").casefold()]=e.text or ""
        s.reset(); return s
    def save(s,out=None):
        """записать посчитанные значения рядом с формулами, остальное в файле не трогать"""
        s.calc(); out=out or s.path; tmp=out+".tmp"; back={f:n for n,f in s.files.items()}
        with zipfile.ZipFile(s.path) as z,zipfile.ZipFile(tmp,"w",zipfile.ZIP_DEFLATED) as o:
            for i in z.infolist():
                d=z.read(i)
                if i.filename in back:
                    V=s.val[back[i.filename]]
                    def g(m):
                        a=re.search(r'\br="([A-Z]+\d+)"',m[1]); f=re.search(r"<((?:\w+:)?)f\b[^>]*?(?:/>|>.*?</\1f>)",m[2],re.S)
                        if not a or not f: return m[0]
                        v=V.get(a1(a[1])); t="e" if isinstance(v,Err) else "b" if isinstance(v,bool) else "str" if isinstance(v,str) else None; w=escape(v) if isinstance(v,str) else str(int(v)) if isinstance(v,bool) else repr(v); p=f[1]
                        return f"<{p}c"+re.sub(r'\s+t="\w+"',"",m[1])+(f' t="{t}"' if t else "")+f">{f[0]}<{p}v>{w}</{p}v></{p}c>"
                    d=re.sub(r"<(?:\w+:)?c\b((?:\s+[\w:]+=\"[^\"]*\")*)\s*>(.*?)</(?:\w+:)?c>",g,d.decode("utf-8"),flags=re.S).encode("utf-8")
                o.writestr(i,d)
        os.replace(tmp,out)
def iso(v): return ser(D.date.fromisoformat(v[:10]))
def shift(t,dr,dc):
    def g(m):
        if m[1] is not None: return m[0]
        return m[2]+(m[3] if m[2] else let(col(m[3])+dc))+m[4]+(m[5] if m[4] else str(int(m[5])+dr))
    return CELL.sub(g,t)
def area(t):
    n,a=t.rsplit("!",1); n=n.strip("'"); a=a.replace("$","").split(":"); return n,*a1(a[0]),*a1(a[-1])
def main(A):
    if not A or A[0] in("-h","--help"): print(__doc__); return
    b=Book.load(A[0]); S=[A[i+1] for i,x in enumerate(A) if x=="--show"]; T=[A[i+1] for i,x in enumerate(A) if x=="--set"]
    for t in T:
        k,v=t.split("=",1); n,r,c,_,_=area(k)
        try: v=float(v)
        except ValueError: pass
        b.cells[n][r,c]=F(v[1:]) if isinstance(v,str) and v.startswith("=") else v
    b.reset()
    if S:
        for t in S:
            n,r1,c1,r2,c2=area(t)
            for r in range(r1,r2+1):
                for c in range(c1,c2+1):
                    v=b.cells[n].get((r,c))
                    if v is not None: w=b.run(lambda:b.get(n,r,c)); print(f"{n}!{let(c)}{r}: {w!r}"+(f"   ={v.t}" if isinstance(v,F) else ""))
    elif T: b.calc()
    else: b.save()
    if S: return
    E=b.errors(); print(f"листов {len(b.order)}, формул {sum(map(len,b.val.values()))}, ячеек с ошибкой {len(E)}"+("" if T else ", значения записаны в файл"))
    for n,a,v in E[:30]: print(f"  {n}!{a}: {v}   ={b.cells[n][a1(a)].t[:120]}")
    if len(E)>30: print(f"  … и ещё {len(E)-30}")
    if b.noprefix: print("нужна приставка _xlfn. в файле, иначе Excel покажет #ИМЯ?: "+", ".join(sorted(b.noprefix)))
    if b.unknown: print("этих функций пересчёт не знает, замените их: "+", ".join(sorted(b.unknown)))
    for t,e in list(b.broken.items())[:10]: print(f"  не разобрать ={t[:120]}: {e}")
if __name__=="__main__": main(sys.argv[1:])
