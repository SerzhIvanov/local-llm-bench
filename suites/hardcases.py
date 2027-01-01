"""Тяжёлые разовые задачи. Эталоны считает перебор при загрузке."""
import itertools,random,json,re
from cases import J,n,has,num,py,sql,SQ,PRE,js
C=[]
def add(id,group,prompt,check,mt=44000): C.append(dict(id=id,group=group,prompt=prompt,check=check,files=(),mode="think",sys=None,mt=mt))
hm=lambda t:f"{t//60:02}:{t%60:02}"
# маршрут с окнами
def route(seed):
    r=random.Random(seed); N=7; P=[(r.randint(0,60),r.randint(0,60)) for _ in range(N+1)]; D=[[0 if i==j else 5+int((abs(a[0]-b[0])**2+abs(a[1]-b[1])**2)**.5*.8)+r.randint(0,6) for j,b in enumerate(P)] for i,a in enumerate(P)]; sv=[0]+[r.choice([5,10,15]) for _ in range(N)]
    def run(o,W):
        t=540; p=0
        for x in o:
            t=max(t+D[p][x],W[x][0])
            if t>W[x][1]: return None
            t+=sv[x]; p=x
        return t+D[p][0]
    while 1:
        W=[(0,0)]+[(lambda a:(a,a+r.choice([60,90,120,200])))(540+r.randint(0,30)*10) for _ in range(N)]; R=sorted((f,o) for o in itertools.permutations(range(1,N+1)) if (f:=run(o,W)))
        if 3<=len(R)<=60 and R[0][0]<R[1][0]: return D,W,sv,R[0],run
for k,sd in enumerate((5,19)):
    D,WN,sv,best,run=route(sd)
    add(f"h_route{k+1}","тяжёлые: логика","Курьер выезжает со склада (точка 0) в 09:00, должен объехать точки 1–7 и вернуться на склад как можно раньше. Приехать в точку можно раньше окна и ждать; начать обслуживание нужно внутри окна (границы включены). Матрица минут в пути (строка — откуда, столбец — куда):\n"+"\n".join(f"{i}: "+" ".join(map(str,x)) for i,x in enumerate(D))+"\nОкна и время обслуживания:\n"+"\n".join(f"{i}: {hm(WN[i][0])}–{hm(WN[i][1])}, {sv[i]} мин" for i in range(1,8))+'\nВерни только JSON: {"order":[7 номеров],"back":"ЧЧ:ММ"}',J(lambda d,b=best,rn=run,W=WN:[("выполнимо",sorted(d["order"])==list(range(1,8)) and rn(d["order"],W) is not None),("время посчитано верно",hm(rn(d["order"],W) or 0)==d["back"]),("оптимум",rn(d["order"],W)==b[0])]))
# логическая сетка 5x4, подсказки до единственности
def grid(seed):
    r=random.Random(seed); A=dict(имя=["Анна","Борис","Вера","Глеб","Дина"],город=["Казань","Омск","Пермь","Томск","Уфа"],язык=["Go","Java","Python","Rust","Swift"],напиток=["вода","какао","кофе","сок","чай"]); K=list(A); PM=list(itertools.permutations(range(5)))
    sol={k:r.choice(PM) for k in K}; pos=lambda s,k,v:s[k][A[k].index(v)]; cl=[]
    def mk():
        a,b=r.sample(K,2); x,y=r.choice(A[a]),r.choice(A[b]); i,j=pos(sol,a,x),pos(sol,b,y); t=lambda k,v:{"имя":f"{v}","город":f"человек из города {v}","язык":f"тот, кто пишет на {v}","напиток":f"тот, кто пьёт {v}"}[k]
        if abs(i-j)==1 and r.random()<.7: return f"{t(a,x)} и {t(b,y)} сидят рядом",lambda s:abs(pos(s,a,x)-pos(s,b,y))==1,{a,b}
        if i!=j and r.random()<.5: x,y,a,b=(x,y,a,b) if i<j else (y,x,b,a); return f"{t(a,x)} сидит где-то левее, чем {t(b,y)}",lambda s:pos(s,a,x)<pos(s,b,y),{a,b}
        if i!=j: return f"{t(a,x)} и {t(b,y)} — разные люди",lambda s:pos(s,a,x)!=pos(s,b,y),{a,b}
    S=[dict(zip(K,x)) for x in itertools.product(PM[::1],repeat=1)] if False else None
    # пары допустимых перестановок по каждой паре признаков, затем сборка
    def count(cl,lim=2):
        f=0
        def ok(s,ks): return all(c[1](s) for c in cl if c[2]<=ks and list(ks)[-1:]!=None)
        L1=PM
        for p0 in L1:
            s={K[0]:p0}
            for p1 in PM:
                s[K[1]]=p1
                if not all(c[1](s) for c in cl if c[2]=={K[0],K[1]}): continue
                for p2 in PM:
                    s[K[2]]=p2
                    if not all(c[1](s) for c in cl if K[2] in c[2] and K[3] not in c[2]): continue
                    for p3 in PM:
                        s[K[3]]=p3
                        if all(c[1](s) for c in cl if K[3] in c[2]):
                            f+=1
                            if f>=lim: return f
        return f
    while len(cl)<16:
        c=mk()
        if c and c[0] not in [x[0] for x in cl]: cl.append(c)
    while count(cl)>1:
        c=mk()
        if c and c[0] not in [x[0] for x in cl]: cl.append(c)
    return A,sol,[c[0] for c in cl]
def grid_case(seed,k):
    A,sol,cl=grid(seed); W=[{q:A[q][sol[q].index(i)] for q in A} for i in range(5)]
    add(f"h_logic{k}","тяжёлые: логика","Пять человек сидят в ряд, места 1–5 слева направо. У каждого своё имя ("+", ".join(A["имя"])+"), город ("+", ".join(A["город"])+"), язык программирования ("+", ".join(A["язык"])+") и напиток ("+", ".join(A["напиток"])+"). Все значения разные.\n"+"\n".join(f"{i+1}. {c[0].upper()+c[1:]}." for i,c in enumerate(cl))+'\nРешение единственное. Верни только JSON-массив из 5 объектов по порядку мест: {"имя":"","город":"","язык":"","напиток":""}',J(lambda d:[("решение",[{q:x[q] for q in A} for x in d]==W)]))
import os
G=os.path.join(os.path.dirname(os.path.abspath(__file__)),"grid.json")
grid_case(31,1); grid_case(47,2)
# математика
def M():
    a=sum(1 for x in itertools.product(range(1,7),repeat=5) if sorted(x)[2]==4)          # медиана пяти кубиков = 4
    b=sum(1 for p in itertools.permutations(range(8)) if all(abs(p[i]-p[i+1])!=1 for i in range(7)))
    c=next(k for k in range(1,10**6) if k%7==3 and k%11==5 and k%13==8 and sum(map(int,str(k)))==20)
    def g(m,memo={}):
        if m==0: return 0
        if m not in memo: s={g(m-t) for t in (1,3,4) if m>=t}; memo[m]=next(i for i in range(9) if i not in s)
        return memo[m]
    d=sum(1 for x in itertools.product(range(1,13),repeat=3) if g(x[0])^g(x[1])^g(x[2])==0)
    e=pow(3,2026**5,10**4+7)
    return a,b,c,d,e
MV=M(); MT=["Бросают пять обычных игральных кубиков (различимых). Сколько из 7776 исходов имеют медиану ровно 4?","Сколько перестановок чисел 1…8, в которых никакие два соседних элемента не отличаются ровно на 1?","Найди наименьшее натуральное число, которое при делении на 7, 11 и 13 даёт остатки 3, 5 и 8 соответственно и имеет сумму цифр 20.","Игра: три кучки камней, ход — взять из одной кучки 1, 3 или 4 камня, проигрывает тот, кто не может ходить. В каждой кучке от 1 до 12 камней. Сколько упорядоченных троек размеров проигрышны для того, кто ходит первым?","Найди остаток от деления 3^(2026^5) на 10007 (это простое число)."]
for i,(t,v) in enumerate(zip(MT,MV)): add(f"h_math{i+1}","тяжёлые: математика",t+' Последней строкой напиши только: ОТВЕТ: число',lambda t,v=v:[("ответ",(re.findall(r"ОТВЕТ:\W*(\d+)",re.sub(r"(?<=\d)[\s,\u00a0](?=\d{3})","",t)) or [""])[-1]==str(v))])
# ревью
REV='''import asyncio, json, time

class Wallets:
    """Кошельки пользователей. Один процесс, много одновременных запросов."""

    def __init__(self, db, bank, cache={}):
        self.db = db
        self.bank = bank
        self.cache = cache
        self.seen = set()

    async def balance(self, user):
        if user in self.cache:
            return self.cache[user]
        row = await self.db.fetch("SELECT balance FROM wallets WHERE user_id = ?", user)
        self.cache[user] = row["balance"]
        return row["balance"]

    async def pay(self, user, amount, key):
        if key in self.seen:
            return "duplicate"
        bal = await self.balance(user)
        if bal < amount:
            return "no money"
        await self.db.execute("UPDATE wallets SET balance = ? WHERE user_id = ?", bal - amount, user)
        self.cache[user] = bal - amount
        self.seen.add(key)
        for attempt in range(3):
            try:
                await asyncio.wait_for(self.bank.transfer(user, amount), timeout=5)
                return "ok"
            except asyncio.TimeoutError:
                time.sleep(2 ** attempt)
        return "failed"

    async def history(self, user, page, size=50):
        q = f"SELECT * FROM ops WHERE user_id = '{user}' LIMIT {size} OFFSET {page * size}"
        return await self.db.fetch_all(q)

    async def notify_all(self, users, text):
        for u in users:
            asyncio.create_task(self.send(u, text))
        return len(users)
'''
add("h_review","тяжёлые: код","Сделай ревью этого кода перед выпуском в платёжный сервис. Перечисли все настоящие ошибки, которые приведут к потере денег, сбоям или дырам в безопасности, с последствиями и исправлением. Мелочи стиля не нужны.\n\n```python\n"+REV+"```",lambda t:[("гонка в pay",has(t,"гонк","race","одновременн","параллельн","конкурент")),("списали, а перевод не прошёл",has(t,"возврат","вернуть","откат","компенс","rollback","не возвращ","списан")),("повтор после таймаута = двойной перевод",has(t,"двойн[а-я]* (перев|спис|плат)","дважды","повторн[а-я]* (перев|плат|спис)","идемпотент")),("time.sleep блокирует",has(t,r"time\.sleep")),("SQL-инъекция",has(t,"инъекц","injection")),("изменяемый cache по умолчанию",has(t,r"cache\s*=\s*\{\}","изменяем[а-я]* (аргумент|значен|объект)","мутабельн","mutable","общий[^.]{0,30}(кэш|словар)")),("отрицательная сумма",has(t,"отрицательн","amount\\s*<=?\\s*0","amount\\s*>\\s*0","negative")),("create_task теряется",has(t,"create_task")),("seen только в памяти",has(t,"перезапуск","рестарт","в памяти","restart")),("нет строки / LIMIT без ORDER BY",has(t,"order by","row[^.]{0,20}none","none[^.]{0,30}row","не существ[^.]{0,30}(кошел|польз)","нет (такого )?(кошел|польз)"))])
# cron
def cron_ref(e,s):
    import datetime as D
    f=e.split(); MN={m:i+1 for i,m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}; DN={m:i for i,m in enumerate("SUN MON TUE WED THU FRI SAT".split())}
    def P(x,lo,hi,nm={}):
        o=set()
        for p in x.upper().split(","):
            p,_,st=p.partition("/"); 
            if p=="*": a,b=lo,hi
            elif "-" in p: a,b=(nm.get(q) if q in nm else int(q) for q in p.split("-"))
            else: a=nm[p] if p in nm else int(p); b=hi if st else a
            o|=set(range(a,b+1,int(st or 1)))
        return o
    mi,ho,dm,mo,dw=P(f[0],0,59),P(f[1],0,23),P(f[2],1,31),P(f[3],1,12,MN),{x%7 for x in P(f[4],0,7,DN)}; t=D.datetime.fromisoformat(s)+D.timedelta(minutes=1)
    while 1:
        w=t.isoweekday()%7; a,b=t.day in dm,w in dw; day=(a or b) if f[2][0]!="*" and f[4][0]!="*" else (a and b)
        if t.month in mo and day:
            if t.hour in ho and t.minute in mi: return t.strftime("%Y-%m-%dT%H:%M")
            t+=D.timedelta(minutes=1)
        else: t=(t+D.timedelta(days=1)).replace(hour=0,minute=0)
CR=[("*/15 9-17 * * MON-FRI","2026-12-18T17:45"),("0 0 29 2 *","2026-03-01T00:00"),("0 12 13 * 5","2026-11-13T12:00"),("5/20 * * * *","2026-12-31T23:45"),("30 6 */10 * 7","2026-12-01T00:00"),("0 0 1,15 jan-mar,Dec *","2026-12-15T00:00"),("59 23 31 * *","2026-04-01T00:00"),("0 8 * * 5-7","2026-12-20T08:00"),("10-30/7 2 1 * SUN","2026-12-06T02:24")]
add("h_cron","тяжёлые: код",PRE+"next_run(expr: str, after: str) -> str: ближайший запуск по cron строго позже after. Формат времени 'ГГГГ-ММ-ДДTЧЧ:ММ'. Пять полей: минута час день_месяца месяц день_недели. Поддержать *, списки, диапазоны, шаги (*/n, a-b/n, a/n — от a до конца), имена JAN–DEC и SUN–SAT без учёта регистра, день недели 0 и 7 — воскресенье. Правило Vixie cron: если и день месяца, и день недели не начинаются с *, достаточно совпадения любого из них; иначе нужны оба. Редкие даты вроде 29 февраля должны находиться быстро.",py([f"next_run({e!r},{s!r})=={cron_ref(e,s)!r}" for e,s in CR]))
add("h_sql_streak","тяжёлые: код",SQ+"Для каждого пользователя найди самую длинную серию подряд идущих календарных дней, в каждый из которых у него был хотя бы один заказ в статусе paid. Выведи id пользователя, длину серии, первую дату серии. Только пользователи с серией от 2 дней. При равной длине берётся более ранняя серия. Сортировка: длина по убыванию, затем id.",sql("WITH d AS(SELECT DISTINCT user_id u,date(created) x FROM orders WHERE status='paid'),g AS(SELECT u,x,julianday(x)-ROW_NUMBER() OVER(PARTITION BY u ORDER BY x) k FROM d),s AS(SELECT u,COUNT(*) n,MIN(x) f FROM g GROUP BY u,k),r AS(SELECT *,ROW_NUMBER() OVER(PARTITION BY u ORDER BY n DESC,f) q FROM s) SELECT u,n,f FROM r WHERE q=1 AND n>=2 ORDER BY n DESC,u"))
add("h_sql_median","тяжёлые: код",SQ+"По каждому городу (NULL показать как 'не указан'): медиана суммы оплаченных заказов (при чётном числе среднее двух средних) и доля выручки, которую дают 20 % самых тратящих пользователей этого города (число пользователей с оплаченными заказами в городе * 0.2, округлить вверх; при равенстве трат выше тот, у кого меньше id), в процентах с 1 знаком. Колонки: город, медиана, доля. Сортировка по городу.",sql("WITH p AS(SELECT COALESCE(city,'не указан') c,u.id u,total t FROM orders o JOIN users u ON u.id=o.user_id WHERE status='paid'),m AS(SELECT c,t,ROW_NUMBER() OVER(PARTITION BY c ORDER BY t) r,COUNT(*) OVER(PARTITION BY c) n FROM p),me AS(SELECT c,AVG(t*1.0) v FROM m WHERE r IN((n+1)/2,(n+2)/2) GROUP BY c),s AS(SELECT c,u,SUM(t) s FROM p GROUP BY c,u),k AS(SELECT c,s,ROW_NUMBER() OVER(PARTITION BY c ORDER BY s DESC,u) r,COUNT(*) OVER(PARTITION BY c) n,SUM(s) OVER(PARTITION BY c) a FROM s) SELECT me.c,me.v,ROUND(100.0*SUM(k.s)/MAX(k.a),1) FROM k JOIN me ON me.c=k.c WHERE r<=(n*2+9)/10 GROUP BY me.c ORDER BY 1"))
# ---------- короткие решения по входящим сообщениям: все люди и сообщения выдуманы
D=[]
SYSJ="Ниже ситуация и варианты действий. Выбери один вариант и ответь только его буквой, без пояснений."
def dec(i,group,state,opts,right):
    L="ABCDEFGH"; t=SYSJ+f"\n\nСитуация:\n{state}\n\nВарианты:\n"+"\n".join(f"{L[k]} = {o}" for k,o in enumerate(opts))+"\n\nБуква:"
    D.append(dict(id=i,group=group,prompt=t,check=lambda a,r=L[right]:[("решение",a.strip()[:1]==r and len(a.strip())<=3)],files=(),mode="fast",sys=None,mt=3000))
HR=["HR / recruiter / talent acquisition person","Someone else"]
for k,(p,r) in enumerate([("Senior Talent Partner at Paylane | Hiring engineers across EMEA",0),("Engineering Manager at Ridewell | We're hiring!",1),("People & Culture Lead, ex-Staywise",0),("Technical Sourcer @ Metricloop",0),("Founder of HR-tech startup PeopleFlow | building ATS software",1),("Career coach for software engineers | ex-recruiter",1),("IT-рекрутер, подбор разработчиков в финтех",0),("Head of Sales, Recruitment Software",1),("Executive Search Consultant — CTO & VP Eng roles",0),("Backend developer, open to work",1),("HRBP | Employer branding | Total rewards",0),("Data Scientist, Talent Analytics team",1)]): dec(f"d_hr{k+1}","быстрые решения","Profile headline: "+p,HR,r)
IN=["Work-related message, leave it for the owner to answer","No message or just a greeting, accept and send the standard thank-you"]
for k,(p,r) in enumerate([("Hi! Let's connect :)",1),("Hello Alex, we have a contract role for a fullstack engineer, 6 months, remote. Interested?",0),("Great to meet fellow developers here. Have a nice day!",1),("Saw your talk on local LLMs. Could you consult our team for a couple of hours?",0),("(empty)",1),("Добрый день! Рад знакомству, давайте дружить контактами.",1),("I liked your repo. Would you be open to a paid collaboration on an MCP server?",0),("I'd like to join your professional network",1)]): dec(f"d_inv{k+1}","быстрые решения","Text of an incoming connection request:\n"+p,IN,r)
HE=["Safe to react with a heart: the conversation is closed, nothing is expected from the owner","Leave unread for the owner: a question, request, offer, or anything about interviews and hiring stages"]
for k,(p,r) in enumerate([("Thanks for accepting! Have a great week.",0),("Thanks! By the way, are you still based in Lisbon?",1),("We'd like to move you to the next stage, I'll share details soon.",1),("Спасибо, взаимно! Хорошего дня",0),("Unfortunately we decided to proceed with other candidates. Best of luck!",1),("Happy to connect too 🙂",0),("If you know a good React dev, send them my way",1),("Congrats on the new project, looks awesome!",0),("Когда будет минутка, гляньте, пожалуйста, моё резюме",1),("Got it, thanks, no further questions from my side.",0),("I run a dev agency, we can cut your costs by 40%. Free call this week",1),("Nice to e-meet you, Alex. Cheers from Lisbon!",0)]): dec(f"d_heart{k+1}","быстрые решения","Last incoming message in a work chat:\n"+p,HE,r)
