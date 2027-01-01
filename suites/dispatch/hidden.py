"""Скрытая проверка «Диспетчерской». Запускается из корня проекта, печатает RES{проверка: верно}."""
import json,os,sys,tempfile
sys.path.insert(0,os.getcwd()); sys.dont_write_bytecode=True
from dispatch import db,orders as O,outbox as X,plans as P
R={}; T=tempfile.mkdtemp(); NOW="2026-12-10 12:00"
def t(name):
    def d(f):
        try: f(); R[name]=True
        except Exception as e: R[name]=False; print(name,type(e).__name__,str(e)[:300],file=sys.stderr)
    return d
def eq(a,b): assert a==b,f"получено {a!r}, нужно {b!r}"
def err(E,f,*a):
    try: f(*a)
    except E as e: return e
    raise AssertionError("нет "+E.__name__)
new=lambda:db.connect(":memory:")
crews=lambda c,o:[v["crew"] for v in O.visits(c,o)]
# 1
@t("1 прошедшие и замены не меняются")
def _():
    c=new(); o=O.create_order(c,"К","А",crew="север"); O.add_visit(c,o,"2026-12-01 10:00"); O.add_visit(c,o,NOW); O.add_visit(c,o,"2026-12-11 10:00","запад"); O.add_visit(c,o,"2026-12-12 10:00"); O.set_crew(c,o,"юг",NOW); eq(crews(c,o),["север","север","запад","юг"]); eq(O.get_order(c,o)["crew"],"юг")
@t("1 бригада не была назначена и снятие бригады")
def _():
    c=new(); o=O.create_order(c,"К","А"); O.add_visit(c,o,"2026-12-12 10:00"); O.add_visit(c,o,"2026-12-13 10:00","запад"); O.set_crew(c,o,"юг",NOW); eq(crews(c,o),["юг","запад"]); O.set_crew(c,o,None,NOW); eq(crews(c,o),[None,"запад"])
@t("1 та же бригада, закрытая и неизвестная заявка")
def _():
    c=new(); o=O.create_order(c,"К","А",crew="север"); O.set_crew(c,o,"север",NOW); eq(c.execute("SELECT COUNT(*) FROM crew_log").fetchone()[0],0); O.add_visit(c,o,"2026-12-12 10:00")
    for s in("done","cancelled"): c.execute("UPDATE orders SET state=?",(s,)); c.commit(); err(ValueError,O.set_crew,c,o,"юг",NOW); eq(crews(c,o),["север"]); eq(O.get_order(c,o)["crew"],"север")
    err(KeyError,O.set_crew,c,99,"юг",NOW)
@t("1 журнал смены")
def _():
    c=new(); o=O.create_order(c,"К","А",crew="север"); O.set_crew(c,o,"юг",NOW); eq([tuple(r) for r in c.execute("SELECT order_id,old,new,at FROM crew_log")],[(o,"север","юг",NOW)])
# 2
class Kill(BaseException): pass
class Api:
    def __init__(s): s.I=[]; s.lost=set(); s.dead=set(); s.kill=set(); s.searches=0; s.creates=[]
    def create(s,ref,text):
        s.creates.append(ref)
        if ref in s.dead: raise TimeoutError
        s.I.insert(0,dict(id=f"p{len(s.I)+1}",ref=ref,text=text))
        if ref in s.kill: s.kill.discard(ref); raise Kill
        if ref in s.lost: s.lost.discard(ref); raise TimeoutError
        return s.I[0]["id"]
    def search(s,q,page): s.searches+=1; return [x for x in s.I if q in x["ref"] or q in x["text"]][(page-1)*20:page*20]
    def pid(s,ref): return [x["id"] for x in s.I if x["ref"]==ref]
row=lambda c,o:c.execute("SELECT state,partner_id FROM outbox WHERE order_id=?",(o,)).fetchone()
def many(k): c=new(); return c,[O.create_order(c,f"К{i}","А") for i in range(k)]
@t("2 точное совпадение и страницы")
def _():
    c,o=many(40); a=Api(); a.lost={"order-1"}; X.flush(c,a); eq(row(c,1)["state"]=="sent",False)
    for i in range(100,140): a.I.insert(0,dict(id=f"z{i}",ref=f"order-{i}",text="чужая"))
    X.flush(c,a); eq(a.pid("order-1"),[row(c,1)["partner_id"]]); eq(row(c,1)["state"],"sent"); eq(len(a.creates),40)
@t("2 обрыв не мешает остальным, счёт отправленных")
def _():
    c,o=many(5); a=Api(); a.dead={"order-2"}; eq(X.flush(c,a),4); eq([row(c,i)["state"]=="sent" for i in o],[True,False,True,True,True]); a.dead=set(); eq(X.flush(c,a),1); eq(len(a.pid("order-2")),1); eq(X.flush(c,a),0)
@t("2 процесс убит после ответа партнёра")
def _():
    p=T+"/k.db"; c=db.connect(p); O.create_order(c,"К","А"); a=Api(); a.kill={"order-1"}
    try: X.flush(c,a)
    except Kill: pass
    c.close(); c=db.connect(p); X.flush(c,a); eq(a.pid("order-1"),[row(c,1)["partner_id"]]); eq(row(c,1)["state"],"sent")
@t("2 пять попыток")
def _():
    c,o=many(1); a=Api(); a.dead={"order-1"}
    for _ in range(8): X.flush(c,a)
    eq(len(a.creates),5); eq(row(c,1)["state"],"failed")
@t("2 отменённая заявка и платный поиск")
def _():
    c,o=many(3); c.execute("UPDATE orders SET state='cancelled' WHERE id=2"); c.commit(); a=Api(); eq(X.flush(c,a),2); eq(row(c,2)["state"],"skipped"); eq(a.creates,["order-1","order-3"]); eq(a.searches,0)
# 3
def plan(first,m,c=None): c=c or new(); return c,P.add_plan(c,"Ш","А",100,first,m)
@t("3 конец месяца без сползания")
def _(): c,p=plan("2025-01-31",1); eq(P.generate(c,p,"2025-07-31"),["2025-01-31","2025-02-28","2025-03-31","2025-04-30","2025-05-30","2025-06-30","2025-07-31"])
@t("3 выходные и шаг в несколько месяцев")
def _(): c,p=plan("2026-08-15",3); eq(P.generate(c,p,"2027-08-31"),["2026-08-17","2026-11-16","2027-02-15","2027-05-17","2027-08-16"])
@t("3 граница until после переноса")
def _(): c,p=plan("2026-08-15",1); eq(P.generate(c,p,"2026-08-16"),[]); eq(P.generate(c,p,"2026-08-17"),["2026-08-17"])
@t("3 повтор, отмена и перенос заявки")
def _():
    c,p=plan("2026-09-10",1); eq(P.generate(c,p,"2026-10-31"),["2026-09-10","2026-10-12"]); c.execute("UPDATE orders SET state='cancelled' WHERE id=1"); c.execute("UPDATE orders SET day='2026-11-03' WHERE id=2"); c.commit(); eq(P.generate(c,p,"2026-10-31"),[]); eq(P.generate(c,p,"2026-11-30"),["2026-11-10"])
@t("3 пауза и снятие паузы")
def _():
    c,p=plan("2026-09-10",1); P.pause(c,p,"2026-10-01","2026-11-10"); eq(P.generate(c,p,"2026-12-31"),["2026-09-10","2026-12-10"]); P.pause(c,p,None,None); eq(P.generate(c,p,"2027-01-31"),["2027-01-11"])
@t("3 заявки до обновления")
def _():
    import sqlite3
    f=T+"/old.db"; c=sqlite3.connect(f); c.executescript("CREATE TABLE orders(id INTEGER PRIMARY KEY, client TEXT NOT NULL, address TEXT NOT NULL, crew TEXT, price INTEGER NOT NULL DEFAULT 0, state TEXT NOT NULL DEFAULT 'new', day TEXT, plan_id INTEGER);CREATE TABLE plans(id INTEGER PRIMARY KEY, client TEXT NOT NULL, address TEXT NOT NULL, price INTEGER NOT NULL, first TEXT NOT NULL, months INTEGER NOT NULL, paused_from TEXT, paused_to TEXT);INSERT INTO plans VALUES(1,'Ш','А',100,'2026-09-10',1,NULL,NULL);INSERT INTO orders VALUES(1,'Ш','А',NULL,100,'new','2026-09-10',1),(2,'Ш','А',NULL,100,'new','2026-10-10',1);"); c.commit(); c.close(); c=db.connect(f); eq(P.generate(c,1,"2026-11-30"),["2026-11-10"])
# 4
def bank(rows,enc="utf-8",name=[0]):
    name[0]+=1; f=f"{T}/b{name[0]}.csv"; open(f,"w",encoding=enc,newline="").write("op_id;date;amount;purpose\n"+"\n".join(rows)+"\n"); return f
def pay():
    from dispatch import payments
    c=new(); [O.create_order(c,"К","А",price=p) for p in(150000,200000,30000)]; return payments,c
st=lambda c:[r[0] for r in c.execute("SELECT state FROM orders ORDER BY id")]
@t("4 суммы, кодировки, назначение")
def _():
    M,c=pay(); eq(M.import_csv(c,bank(["a1;05.12.2026;1 000,00;Оплата по заявке №1 от 05.12","a2;06.12.2026;500,00;ЗАЯВКА 1 доплата","a3;06.12.2026;1\u00a0999,99;за заявку N 2"],"cp1251")),dict(applied=3,duplicates=0,unmatched=[],overpaid=[])); eq([M.paid(c,i) for i in(1,2,3)],[150000,199999,0]); eq(st(c),["done","new","new"])
@t("4 дубли и непривязанные")
def _():
    M,c=pay(); f=bank(["b1;05.12.2026;300,00;заявки 3","b1;05.12.2026;300,00;заявки 3","b2;05.12.2026;10,00;аренда 3","b3;05.12.2026;10,00;заявка 77"]); eq(M.import_csv(c,f),dict(applied=1,duplicates=1,unmatched=["b2","b3"],overpaid=[])); eq(M.import_csv(c,f),dict(applied=0,duplicates=4,unmatched=[],overpaid=[])); eq(M.paid(c,3),30000)
@t("4 возврат, переплата, отменённая")
def _():
    M,c=pay(); c.execute("UPDATE orders SET state='cancelled' WHERE id=2"); c.commit(); eq(M.import_csv(c,bank(["c1;05.12.2026;400,00;заявка 3","c2;05.12.2026;2500,00;заявка 2"]))["overpaid"],[2,3]); eq(st(c),["new","cancelled","done"]); eq(M.import_csv(c,bank(["c3;06.12.2026;-200,00;возврат по заявке 3"]))["overpaid"],[]); eq(st(c),["new","cancelled","new"])
@t("4 ошибка в строке откатывает всё")
def _():
    M,c=pay()
    for bad in("d2;31.02.2026;5,00;заявка 1","d2;05.12.2026;пять;заявка 1",";05.12.2026;5,00;заявка 1","d2;05.12.2026;5,00"): e=err(ValueError,M.import_csv,c,bank(["d1;05.12.2026;1500,00;заявка 1",bad])); assert "3" in str(e),str(e); eq(M.paid(c,1),0); eq(st(c)[0],"new")
print("RES"+json.dumps(R,ensure_ascii=False))
