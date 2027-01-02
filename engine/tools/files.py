"""Выкладывает в tasks/files ровно те файлы, которые получает модель, чтобы их можно было посмотреть глазами: python3 engine/tools/files.py.
С --check сверяет, что они не разошлись с заданиями. Папки table6 и table7 собирает tools/workbook.py."""
import contextlib,io,json,os,shutil,subprocess,sys,tempfile,time,urllib.request
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,R+"/engine"); sys.dont_write_bytecode=True; T=R+"/tasks/files"
import cases,tables,scen,hard_agents,specialists
AG={**scen.S,**hard_agents.S,**specialists.O}
def made(t):
    """собрать всё во временную папку"""
    for k,v in AG.items():
        d=f"{t}/{k}/work"; os.makedirs(d)
        with contextlib.redirect_stdout(io.StringIO()): v["setup"](d)
        for f in os.listdir(f"{t}/{k}"):   # почта лежит рядом с рабочей папкой
            if f!="work": shutil.move(f"{t}/{k}/{f}",d)
        for f in os.listdir(d): shutil.move(f"{d}/{f}",f"{t}/{k}/{f}")
        os.rmdir(d); shutil.rmtree(f"{t}/{k}/.git",ignore_errors=True)
    p=subprocess.Popen([sys.executable,R+"/engine/shop.py","18397"]); u="http://127.0.0.1:18397"
    try:
        for _ in range(50):
            try: urllib.request.urlopen(u+"/state",timeout=1); break
            except OSError: time.sleep(.1)
        for n,a in [("каталог-1","/"),("каталог-2","/?page=2"),("доставка","/delivery"),("корзина","/cart")]+[(f"товар-{i}",f"/p/{i}") for i in range(1,8)]: w(f"{t}/browser/{n}.html",urllib.request.urlopen(u+a,timeout=5).read().decode())
    finally: p.terminate(); p.wait()
    C={c["id"]:c for c in cases.C}
    for k in("t_log","t_longcode"): w(f"{t}/questions/{k}.txt",C[k]["prompt"])
    for c in tables.cases():
        if "_html_" in c["id"]: w(f"{t}/tables/{c['id']}.html",'<!doctype html><meta charset=utf-8><style>body{font:15px sans-serif;margin:24px}table{border-collapse:collapse;margin:12px 0 28px}td,th{border:1px solid #bbb;padding:5px 9px;text-align:left}</style>\n'+c["prompt"].split("Ответь на вопросы по таблицам.")[0])
def w(p,t): os.makedirs(os.path.dirname(p),exist_ok=True); open(p,"w",encoding="utf-8").write(t)
def tree(d): return {os.path.relpath(os.path.join(a,f),d):open(os.path.join(a,f),"rb").read() for a,_,F in os.walk(d) for f in F if f!=".DS_Store" and "__pycache__" not in a}
if __name__=="__main__":
    with tempfile.TemporaryDirectory() as t:
        t=os.path.realpath(t); made(t); bad=[]
        for k in sorted(os.listdir(t)):
            if tree(f"{t}/{k}")!=(tree(f"{T}/{k}") if os.path.isdir(f"{T}/{k}") else None) and os.listdir(f"{t}/{k}"):
                bad.append(k)
                if "--check" not in sys.argv: shutil.rmtree(f"{T}/{k}",ignore_errors=True); shutil.copytree(f"{t}/{k}",f"{T}/{k}")
    rd=lambda p:open(p,"rb").read(); X=[n for n in(6,7) if rd(f"{T}/table{n}/tools/recalc.py")!=rd(R+"/engine/workbook/recalc.py") or rd(f"{T}/table{n}/ОПИСАНИЕ.md")!=rd(T+"/table6/ОПИСАНИЕ.md")]; bad+=[f"table{n}: запустите tools/workbook.py" for n in X]
    c="--check" in sys.argv; print((("файлы заданий устарели: " if c else "обновлены: ")+", ".join(bad)) if bad else "файлы заданий совпадают с тем, что получает модель"); sys.exit(bool(bad) and c)
