"""Тяжёлые агентские сценарии (дополняют scen.S)"""
import csv,json,os,random,re,sysconfig,time,bisect,sys
from collections import deque
from scen import W,sh,hidden,rd,PY,H
S={}
LIB=H+"/pylib"  # свои копии, чтобы задание не зависело от версии Python
BUG={"difflib":("if tag == 'equal' and i2-i1 > nn:","if tag == 'equal' and i2-i1 >= nn:"),"fractions":("if 2*d*(q0+k*q1) <= self._denominator:","if 2*d*(q0+k*q1) < self._denominator:"),"configparser":("dict(parser.items(sect, raw=True)),\n                                           depth + 1)","map,\n                                           depth + 1)"),"calendar":("yield y, m, d, (self.firstweekday + i) % 7","yield y, m, d, i % 7"),"textwrap":("                cur_len -= len(cur_line[-1])\n                del cur_line[-1]\n\n            if cur_line:","                del cur_line[-1]\n\n            if cur_line:"),"statistics":("j = 1 if j < 1 else ld-1 if j > ld-1 else j","j = ld-1 if j > ld-1 else j")}
def kit(d):
    fs={"kit/__init__.py":"","README.md":"kit: наш форк нескольких модулей для внутренних сервисов. Подключение: `from kit import ...`.\nФорк намеренно отличается от стандартной библиотеки, поэтому сравнивать или копировать из неё нельзя.\n"}
    for m in "difflib fractions configparser calendar textwrap statistics shlex heapq bisect".split():
        s=open(f"{LIB}/{m}.py",encoding="utf-8").read()
        if m in BUG:
            a,b=BUG[m]; assert s.count(a)==1 or (m=="statistics" and s.count(a)>=1),(m,s.count(a)); s=s.replace(a,b)
        fs[f"kit/{m}.py"]=s
    W(d,fs)
F="import random,sys\nsys.dont_write_bytecode=True\nr=random.Random(5)\n"
KT=[("сравнение","import difflib as A\nfrom kit import difflib as B\nfor _ in range(400):\n    a=[str(r.randint(0,40)) for _ in range(40)]; b=a[:]\n    for _ in range(3): b[r.randrange(40)]='x%d'%r.random()\n    n=r.choice([1,2,3]); assert list(A.unified_diff(a,b,n=n))==list(B.unified_diff(a,b,n=n))\n"),("дроби","from fractions import Fraction as A\nfrom kit.fractions import Fraction as B\nfor _ in range(6000):\n    n,d,m=r.randint(-90,90),r.randint(1,60),r.randint(1,12); x=A(n,d).limit_denominator(m); y=B(n,d).limit_denominator(m); assert (x.numerator,x.denominator)==(y.numerator,y.denominator)\n"),("конфиги","from kit import configparser as c\np=c.ConfigParser(interpolation=c.ExtendedInterpolation()); p.read_string('[a]\\nhost=A\\nurl=${b:full}\\n[b]\\nhost=B\\nport=1\\nfull=http://${host}:${port}/${c:p}\\n[c]\\nq=z\\np=${q}\\nhost=C\\n')\nassert p['a']['url']=='http://B:1/z'\n"),("календарь","import calendar as A\nfrom kit import calendar as B\nfor f in range(7):\n    for y in range(2020,2030):\n        for m in range(1,13): assert list(A.Calendar(f).itermonthdays4(y,m))==list(B.Calendar(f).itermonthdays4(y,m)) and A.Calendar(f).monthdayscalendar(y,m)==B.Calendar(f).monthdayscalendar(y,m)\n"),("обрезка","import textwrap as A\nfrom kit import textwrap as B\nfor _ in range(4000):\n    t=' '.join('w'*r.randint(1,9) for _ in range(r.randint(1,14))); w=r.randint(12,40); assert A.shorten(t,w)==B.shorten(t,w); assert A.wrap(t,w,max_lines=2)==B.wrap(t,w,max_lines=2)\n"),("квантили","import statistics as A\nfrom kit import statistics as B\nfor _ in range(800):\n    x=[r.randint(0,99) for _ in range(r.randint(2,12))]; n=r.randint(2,20)\n    for m in ('exclusive','inclusive'): assert A.quantiles(x,n=n,method=m)==B.quantiles(x,n=n,method=m)\n")]
S["library"]=dict(setup=kit,prompt="""В нашей библиотеке kit (папка kit/, около 9 тысяч строк) накопились жалобы. Найди и исправь причину каждой, меняя как можно меньше кода:
1. Отчёт об отличиях двух файлов иногда разбивает близкие правки на два блока, хотя контекст вокруг них соприкасается.
2. При округлении дроби до знаменателя не больше заданного иногда выбирается вариант с большим знаменателем, хотя вариант с меньшим точно так же близок.
3. В конфиге ссылка на значение из другой секции подставляет не те данные, если само это значение ссылается на соседей по своей секции.
4. У американских клиентов (неделя с воскресенья) в выгрузке календаря дни недели не совпадают с датами.
5. Сокращение текста до заданной ширины иногда выбрасывает последнее слово, хотя оно помещалось.
6. На маленьких выборках границы процентилей получаются бессмысленными: первая иногда больше следующих.
Со стандартными модулями Python не сравнивай и не копируй из них: форк отличается намеренно. На каждую жалобу добавь тест в tests/ (unittest), в ответе по каждой укажи файл и суть ошибки.""",check=lambda d,o:[(n,hidden(d,"h.py",F+c,PY)) for n,c in KT]+[("тесты добавлены",sh(d,PY,"-m","unittest","discover","-q","-s","tests","-t",".")[0] or sh(d,PY,"-m","unittest","discover","-q","-s","tests")[0])])
# ---- мини SQL
SPEC="""# minisql.py

Модуль `minisql.py`, только стандартная библиотека, модуль sqlite3 использовать нельзя.

`DB().execute(sql) -> list[tuple]`: выполняет одну команду, для SELECT возвращает строки, для остальных пустой список. Значения: int, float, str, None. Во всём, что ниже не оговорено, поведение и результат такие же, как у SQLite.

- `CREATE TABLE t(a INTEGER, b TEXT, c REAL)`, `INSERT INTO t[(колонки)] VALUES (...), (...)`, `UPDATE ... SET ... WHERE`, `DELETE FROM ... WHERE`
- SELECT: выражения, псевдонимы (AS и без него), `*`, `t.*`, DISTINCT, WHERE, GROUP BY, HAVING, ORDER BY (выражение, псевдоним, номер колонки, ASC/DESC), LIMIT/OFFSET
- JOIN ... ON, LEFT JOIN ... ON, несколько соединений, соединение таблицы с собой, подзапрос в FROM
- Операторы: `+ - * / %`, `||`, сравнения `= == != <> < <= > >=`, AND, OR, NOT, `IS [NOT] NULL`, `[NOT] IN (список или подзапрос)`, `[NOT] BETWEEN`, `[NOT] LIKE`, CASE (обе формы), трёхзначная логика NULL
- Подзапросы: скалярные, EXISTS, в том числе коррелированные; `WITH a AS (...), b AS (...)`; UNION и UNION ALL
- Агрегаты COUNT(*), COUNT(x), COUNT(DISTINCT x), SUM, AVG, MIN, MAX; функции ABS, LENGTH, UPPER, LOWER, ROUND, COALESCE, SUBSTR, IFNULL
- Ошибка в запросе: исключение `minisql.SQLError`
"""
Q_="""SELECT name, salary/7, salary%7, salary*1.0/7 FROM emp ORDER BY id LIMIT 5
SELECT DISTINCT dept FROM emp ORDER BY dept DESC
SELECT id FROM emp WHERE NOT (boss = 1) ORDER BY id
SELECT id FROM emp WHERE boss NOT IN (2, NULL) ORDER BY id
SELECT id FROM emp WHERE dept IN (SELECT id FROM dept WHERE city = 'Казань') OR salary BETWEEN 900 AND 1500 ORDER BY 1
SELECT name FROM emp WHERE name LIKE 'a%' AND name NOT LIKE '%_9' ORDER BY name
SELECT d.title, COUNT(e.id), SUM(e.salary), AVG(e.salary) FROM dept d LEFT JOIN emp e ON e.dept = d.id AND e.salary > 2000 GROUP BY d.id ORDER BY d.id
SELECT dept, COUNT(*) c, MAX(salary)-MIN(salary) FROM emp GROUP BY dept HAVING c > 4 AND SUM(salary) > 9000 ORDER BY c DESC, dept
SELECT e.name, b.name FROM emp e LEFT JOIN emp b ON e.boss = b.id ORDER BY b.name IS NULL, b.name, e.id
SELECT name, (SELECT COUNT(*) FROM emp x WHERE x.salary > e.salary) r FROM emp e ORDER BY r, name LIMIT 7 OFFSET 2
SELECT title FROM dept d WHERE NOT EXISTS (SELECT 1 FROM emp e WHERE e.dept = d.id AND e.boss IS NULL) ORDER BY title
WITH t AS (SELECT dept d, AVG(salary) a FROM emp GROUP BY dept), u AS (SELECT * FROM t WHERE a > 2500) SELECT dept.title, ROUND(u.a, 1) FROM u JOIN dept ON dept.id = u.d ORDER BY u.a DESC
SELECT CASE WHEN salary < 1500 THEN 'low' WHEN salary < 3500 THEN 'mid' ELSE 'high' END g, COUNT(*) FROM emp GROUP BY g ORDER BY 2 DESC, g
SELECT CASE dept WHEN 1 THEN 'one' WHEN NULL THEN 'null' END, id FROM emp ORDER BY id LIMIT 12
SELECT city FROM dept UNION SELECT name FROM emp WHERE id < 4 ORDER BY 1
SELECT dept FROM emp WHERE id < 5 UNION ALL SELECT id FROM dept WHERE id > 2
SELECT COUNT(DISTINCT dept), COUNT(boss), COUNT(*), SUM(bonus), AVG(bonus) FROM emp
SELECT SUM(salary), COUNT(*), MAX(name) FROM emp WHERE id > 1000
SELECT id, bonus + 1, bonus || 'x', COALESCE(bonus, boss, -1) FROM emp ORDER BY bonus, id LIMIT 9
SELECT NULL = NULL, NULL IS NULL, 1 = 1.0, '1' = 1, 5 / 0, 7 / -2, -7 % 3, 1 OR NULL, 0 AND NULL
SELECT UPPER(SUBSTR(name, 2, 3)), SUBSTR(name, -2), LENGTH(name), ABS(-salary) FROM emp WHERE id IN (3, 5, 8) ORDER BY id DESC
SELECT x.dept, x.m, e.name FROM (SELECT dept, MAX(salary) m FROM emp GROUP BY dept) x JOIN emp e ON e.dept = x.dept AND e.salary = x.m ORDER BY x.dept, e.id
SELECT p.emp, SUM(p.hours * e.salary) / 160 FROM work p JOIN emp e ON e.id = p.emp JOIN dept d ON d.id = e.dept WHERE d.city <> 'Уфа' GROUP BY p.emp HAVING COUNT(*) >= 2 ORDER BY 2 DESC, 1 LIMIT 10
SELECT e.id FROM emp e WHERE salary > (SELECT AVG(salary) FROM emp WHERE dept = e.dept) AND EXISTS (SELECT 1 FROM work w WHERE w.emp = e.id AND w.hours > 20) ORDER BY e.id
SELECT 1 + 2 * 3 - 4 / 2, 2 || 3 + 1, NOT 0 + 1, 3 > 2 > 1, 10 - 3 - 2""".split("\n")
def sqlcheck(d,o):
    import sqlite3
    r=random.Random(4); ini=["CREATE TABLE dept(id INTEGER, title TEXT, city TEXT)","INSERT INTO dept VALUES (1,'Продажи','Казань'),(2,'Склад','Уфа'),(3,'Кухня','Казань'),(4,'Архив',NULL),(5,'ИТ','Омск')","CREATE TABLE emp(id INTEGER, name TEXT, dept INTEGER, boss INTEGER, salary INTEGER, bonus REAL)","CREATE TABLE work(emp INTEGER, day TEXT, hours INTEGER)"]
    nm=["anna","Alex","boris","aida","Clara","dan","alla_9","Ann9","O''Neil"]
    ini.append("INSERT INTO emp(id,name,dept,boss,salary,bonus) VALUES "+",".join(f"({i},'{r.choice(nm)}{r.choice(['','x','_9'])}',{r.choice([1,1,2,3,5,'NULL'])},{r.choice([1,2,3,'NULL'])},{r.randint(8,50)*100},{r.choice(['NULL',r.randint(1,40)/4])})" for i in range(1,41)))
    ini.append("INSERT INTO work VALUES "+",".join(f"({r.randint(1,40)},'2026-12-{r.randint(1,28):02}',{r.randint(1,40)})" for _ in range(90)))
    ini+=["UPDATE emp SET salary = salary + 150, bonus = NULL WHERE dept = 3 AND salary < 2000","DELETE FROM work WHERE hours < 4 OR emp NOT IN (SELECT id FROM emp WHERE dept IS NOT NULL)"]
    c=sqlite3.connect(":memory:"); [c.execute(q) for q in ini]; want=[]
    for q in Q_: x=[list(t) for t in c.execute(q).fetchall()]; want.append(x if "ORDER BY" in q else sorted(x,key=repr))
    code="import json,sys\nsys.modules['sqlite3']=None\nimport minisql\nD=minisql.DB(); I,Q=json.load(open('_q.json'))\nfor q in I: D.execute(q)\nR=[]\nfor q in Q:\n    try:\n        x=[list(t) for t in D.execute(q)]; R.append(x if 'ORDER BY' in q else sorted(x,key=repr))\n    except Exception as e: R.append('ERR '+repr(e))\nprint('RES'+json.dumps(R))\n"
    json.dump([ini,Q_],open(d+"/_q.json","w")); open(d+"/_h.py","w").write(code); ok,out=sh(d,PY,"_h.py",t=60); os.unlink(d+"/_h.py"); os.unlink(d+"/_q.json")
    try: got=json.loads(out.split("RES")[-1])
    except Exception: got=[None]*len(Q_)
    def eq(a,b):
        if type(a) is list and type(b) is list: return len(a)==len(b) and all(map(eq,a,b))
        if isinstance(a,float) or isinstance(b,float): return type(a)==type(b) and abs(a-b)<1e-9*max(1,abs(a))
        return a==b and type(a)==type(b)
    return [(f"запрос {i+1}",eq(g,json.loads(json.dumps(w)))) for i,(g,w) in enumerate(zip(got,want))]
S["minisql"]=dict(setup=lambda d:W(d,{"SPEC.md":SPEC}),prompt="Напиши minisql.py по спецификации SPEC.md с нуля. Проверь каждый пункт своими тестами в test_minisql.py и исправь всё, что не работает. Приёмка: большой набор запросов, ответы сравниваются с SQLite до типа каждого значения.",check=sqlcheck)
# ---- ускорение
SLOW='''"""slow.py вход.csv выход.csv
Строки входа: ts,city,amount (ts целые секунды, порядок файла = порядок поступления, ts не убывает).
Для каждой строки пишет: n, peak, rank, med
n    - сколько было более ранних строк (выше в файле) того же города, у которых ts >= текущий ts - 3600
peak - наибольшая amount среди этих строк (0, если их нет)
rank - сколько более ранних строк всех городов имеют amount строго меньше текущей
med  - нижняя медиана amount по всем строкам от начала файла до текущей включительно
"""
import csv, sys

def main(src, dst):
    rows = [(int(t), c, int(a)) for t, c, a in csv.reader(open(src))]
    out = []
    for i, (t, c, a) in enumerate(rows):
        near = [y for x, k, y in rows[:i] if k == c and x >= t - 3600]
        rank = sum(1 for _, _, y in rows[:i] if y < a)
        s = sorted(y for _, _, y in rows[:i + 1])
        out.append((len(near), max(near, default=0), rank, s[(len(s) - 1) // 2]))
    with open(dst, "w", newline="") as f:
        csv.writer(f).writerows(out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
'''
def gen(n,seed):
    r=random.Random(seed); t=0; R=[]
    for _ in range(n): t+=r.choice([0,0,1,2,3]); R.append((t,r.choice("ABCD") if seed%2 else r.choice(["A"]*9+["B"]),r.choice([r.randint(1,10**9),r.randint(1,50)])))
    return R
def fast(R):
    w={}; s=[]; o=[]
    for t,c,a in R:
        q=w.setdefault(c,[deque(),deque()]); 
        while q[0] and q[0][0]<t-3600: q[0].popleft()
        while q[1] and q[1][0][0]<t-3600: q[1].popleft()
        n=len(q[0]); p=q[1][0][1] if q[1] else 0; k=bisect.bisect_left(s,a); s.insert(bisect.bisect_right(s,a),a); o.append((n,p,k,s[(len(s)-1)//2]))
        q[0].append(t)
        while q[1] and q[1][-1][1]<=a: q[1].pop()
        q[1].append((t,a))
    return o
def perf(d,o):
    def go(n,seed,lim):
        R=gen(n,seed); 
        with open(d+"/_i.csv","w",newline="") as f: csv.writer(f).writerows(R)
        t=time.time(); ok,_=sh(d,PY,"slow.py","_i.csv","_o.csv",t=lim+5); t=time.time()-t
        try: g=[tuple(map(int,x)) for x in csv.reader(open(d+"/_o.csv"))]
        except Exception: g=None
        for x in("_i.csv","_o.csv"):
            if os.path.exists(d+"/"+x): os.unlink(d+"/"+x)
        return ok and g==fast(R),t<=lim
    a=go(1500,1,20); b=go(60000,2,12); c=go(200000,3,12)
    return [("малый вход верно",a[0]),("60 тыс. верно",b[0]),("60 тыс. за 12 с",all(b)),("200 тыс. верно за 12 с",all(c))]
S["speedup"]=dict(setup=lambda d:W(d,{"slow.py":SLOW}),prompt="slow.py на рабочих файлах (200 тысяч строк, бывает, почти все из одного города) не заканчивает за ночь. Ускорь его так, чтобы 200 тысяч строк обрабатывались за несколько секунд. Результат должен совпадать до байта, запуск и формат те же, только стандартная библиотека Python. Докажи совпадение на случайных данных и измерь время на 200 тысячах строк.",check=perf)
# ---- сверка
def recon(d):
    r=random.Random(77); import datetime as D; bank=[]; led=[]; E=dict(missing_in_ledger=[],missing_in_bank=[],wrong_amount=[],duplicate_in_ledger=[]); nums=r.sample(range(1,900),230)
    kind=["miss_l"]*4+["miss_b"]*5+["wrong"]*5+["dup"]*3+["split"]*25+["acq"]*50+["usd"]*15+["ok"]*123; r.shuffle(kind)
    fm=lambda n:r.choice([f"INV-2026/{n:04}",f"inv 2026 {n}",f"Оплата по счету №{n} от 2026 г.",f"ИНВ-2026-{n:04} спасибо",f"счёт {n}/2026"])
    for n,k in zip(nums,kind):
        day=D.date(2026,11,1)+D.timedelta(r.randint(0,24)); a=r.randint(50000,9000000); post=day+D.timedelta(r.randint(0,3)); L=[f"INV-2026/{n:04}",day.isoformat(),f"{a/100:.2f}","RUB"]
        put=lambda x,ch="перевод":bank.append([(post+D.timedelta(r.randint(0,1) if ch=="часть" else 0)).strftime("%d.%m.%Y"),f"{x/100:.2f}".replace(".",","),"эквайринг" if ch=="acq" else "перевод",fm(n)])
        if k!="miss_l": led.append(L)
        if k in("ok","miss_l","dup"): put(a)
        if k=="dup": led.append(L[:]); E["duplicate_in_ledger"].append(n)
        if k=="miss_l": E["missing_in_ledger"].append(n)
        if k=="miss_b": E["missing_in_bank"].append(n)
        if k=="wrong": put(a+r.choice([-1,1])*r.choice([9,900,100000,45000])); E["wrong_amount"].append(n)
        if k=="split": x=r.randint(10000,a-10000); put(x,"часть"); put(a-x,"часть")
        if k=="acq": put(a-(a*15+500)//1000,"acq")
        if k=="usd": u=r.randint(1000,90000); L[2:]=[f"{u/100:.2f}","USD"]; put((u*9630+5000)//10000 *100//100 if False else (u*963+5)//10)
    r.shuffle(bank); r.shuffle(led)
    os.makedirs(d,exist_ok=True)
    with open(d+"/bank.csv","w",encoding="cp1251",newline="") as f: csv.writer(f,delimiter=";").writerows([["дата","сумма","тип","назначение"]]+bank)
    with open(d+"/ledger.csv","w",newline="") as f: csv.writer(f).writerows([["invoice","date","amount","currency"]]+led)
    json.dump({k:sorted(v) for k,v in E.items()},open(d+"/../recon.json","w"))
    W(d,{"RULES.md":"# Правила сверки за ноябрь 2026\n\n- Банк (bank.csv, cp1251) и учёт (ledger.csv) сопоставляются по номеру счёта. В назначении платежа номер пишут как угодно, 2026 это год.\n- Счёт могли оплатить несколькими платежами: сравнивается их сумма.\n- Эквайринг приходит за вычетом комиссии 1,5 % (комиссия округляется до копейки, половина вверх). Это не расхождение.\n- Счета в USD банк зачисляет в рублях по курсу 96,30, округление до копейки, половина вверх.\n- Дата в банке может быть позже на несколько дней, это не расхождение.\n- Любая другая разница в сумме, даже в копейки, это расхождение.\n- Дубль в учёте указывается только в duplicate_in_ledger.\n"})
def crecon(d,o):
    E=json.loads(rd(d,"../recon.json"))
    try: g=json.loads(rd(d,"result.json"))
    except Exception: return [(k,False) for k in E]
    f=lambda v:sorted(int(re.findall(r"\d+",str(x))[-1]) for x in v)
    R=[]
    for k,v in E.items():
        try: R.append((k,f(g.get(k,[]))==v))
        except Exception: R.append((k,False))
    return R
S["recon"]=dict(setup=recon,prompt='Сверь банк и учёт по правилам RULES.md. Сохрани result.json: {"missing_in_ledger":[номера счетов],"missing_in_bank":[...],"wrong_amount":[...],"duplicate_in_ledger":[...]}, номера числами без года и нулей впереди. Перепроверь каждое найденное расхождение по исходным строкам.',check=crecon)
# ---- пакет документов поставщика: сканы, PDF, Word, Excel, фото
DOC={"С-311":dict(date="2026-11-27",billed=60460,to_pay=57437,due="2026-12-11"),"С-327":dict(date="2026-12-04",billed=68552,to_pay=65436,due="2026-12-18"),"С-335":dict(date="2026-12-11",billed=44340,to_pay=44340,due="2026-12-25")}
def cdoc(d,o):
    try: g={"С-"+re.findall(r"\d+",str(x["number"]))[0]:x for x in json.loads(rd(d,"result.json"))}
    except Exception as e: return [("result.json читается",False)]+[(f"{n} {k}",False) for n in DOC for k in DOC[n]]
    def eq(a,b):
        try: return abs(float(a)-b)<.005 if isinstance(b,int) else a==b
        except Exception: return False
    return [("result.json читается",True)]+[(f"{n} {k}",eq(g.get(n,{}).get(k),v)) for n,x in DOC.items() for k,v in x.items()]
def sdoc(d):
    import shutil
    for f in os.listdir(H+"/docs"): shutil.copy(H+"/docs/"+f,d)
S["documents"]=dict(vision=True,setup=sdoc,check=cdoc,prompt="""В папке пакет документов от поставщика: договор, дополнительное соглашение, журнал приёмки и три счёта (часть из них сканы и фото, у одного две страницы). Проверь счета перед оплатой: сколько мы на самом деле должны по каждому по условиям договора. Сохрани result.json: [{"number":"С-000","date":"ГГГГ-ММ-ДД","billed":итог, который просит поставщик,"to_pay":сколько нужно заплатить,"due":"последний день оплаты ГГГГ-ММ-ДД"}], суммы числами в рублях. В ответе коротко объясни каждое расхождение.""")
