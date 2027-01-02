"""Папки результатов: прогон сохраняется без следов компьютера, таблицы собираются, заметки человека целы."""
import json,os,sys,tempfile
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path[:0]=[R+"/engine",R]; sys.dont_write_bytecode=True
import bench,results
class M: name="m-4bit"; id="/Users/x/models/M-4bit"; url="http://10.1.2.3:8000/v1"; fast={}; think={}; agent={}; parallel=1; context=1; sees={"text"}
H=os.path.expanduser("~")
with tempfile.TemporaryDirectory() as d:
    results.BASE=d; open(d+"/README.md","w").write("верх\n<!-- таблица -->\nпусто\n<!-- конец таблицы -->\nниз\n")
    def put(name,v,score):
        results.VERSION=v; M.name=name; p=results.folder(name); results.saver(M,"quick",p+"/data/quick.json")(dict(wall=60,res=[dict(id="a",group="выбор",score=score,text=H+"/secret http://10.1.2.3:8000 10.1.2.3"),dict(id="b",group="выбор",score=1)])); return p
    p=put("m-4bit","1",0); results.report(bench.SUITES); assert open(d+"/README.md").read().count("не измеряли")==2
    x=json.load(open(p+"/data/quick.json")); json.dump({**x,"memory":dict(avg_gib=20.04,max_gib=31.5,samples=10)},open(p+"/data/quick.json","w"),ensure_ascii=False); json.dump({**x,"suite":"hard","memory":dict(avg_gib=30.04,max_gib=25,samples=30)},open(p+"/data/hard.json","w"),ensure_ascii=False)
    results.report(bench.SUITES); s=open(d+"/README.md").read(); assert "средняя, ГиБ | 27,5 |" in s and "максимум, ГиБ | 31,5 |" in s,s
    os.unlink(p+"/data/hard.json"); assert results.failed(p+"/data/quick.json")==["a"]
    q=p+"/data/quick-retry.json"; json.dump({**x,"res":[dict(id="a",score=1)]},open(q,"w"),ensure_ascii=False); results.report(bench.SUITES); s=open(d+"/README.md").read(); assert "(повтор невыполненного) | 1/1, балл 100% |" in s and "Время: quick (повтор невыполненного)" in s,s
    json.dump({**x,"done":False},open(p+"/data/quick.json","w"),ensure_ascii=False); results.report(bench.SUITES); assert "Время: quick (не закончено)" in open(d+"/README.md").read(); json.dump({**x,"done":True},open(p+"/data/quick.json","w"),ensure_ascii=False); results.report(bench.SUITES); assert "не закончено" not in open(d+"/README.md").read()
    os.unlink(q); raw=open(p+"/data/quick.json").read(); assert H not in raw and "10.1.2.3" not in raw and json.loads(raw)["served"]=="M-4bit",raw
    os.makedirs(p+"/works/rules/site-0/work"); open(p+"/data/hard-part.json","w").write("не json")
    results.report(bench.SUITES); t=open(p+"/README.md").read(); assert "1/2, балл 50%" in t and "works/rules/site-0" in t,t
    open(p+"/README.md","a").write("моя заметка\n"); put("m-8bit","1",1); results.report(bench.SUITES); s=open(d+"/README.md").read()
    assert open(p+"/README.md").read().count("моя заметка")==1 and s.startswith("верх") and s.endswith("низ\n") and "2/2, балл 100%" in s and "Внимание" not in s,s
    put("m-8bit","2",1); results.report(bench.SUITES); assert "Внимание" in open(d+"/README.md").read()
    open(p+"/works/rules/site-0/work/a.js","w").write(H); assert [w for _,w in results.audit()]==["есть путь к домашней папке"]
    # два прохода: пройденное пропускается, оборванное идёт заново, на максимуме только невыполненное, большие проекты только на максимуме
    import subprocess; real=subprocess.run; ran=[]; subprocess.run=lambda c,**k:(ran.append(c[3:]),type("R",(),{"returncode":0}))[1]
    try: bench.minmax("m-4bit","m-8bit",["quick","hard","big"])
    except SystemExit as e: assert not e.code
    finally: subprocess.run=real
    assert ran==[["hard","--model","m-4bit"],["quick","--model","m-8bit","--failed","m-4bit"],["hard","--model","m-8bit","--failed","m-4bit"],["big","--model","m-8bit"]],ran
    try: results.folder("../x"); raise AssertionError("принято имя ../x")
    except SystemExit: pass
import projects
assert [k for k,_ in projects.pick("dispatch",["dispatch-2","3"])]==["2","3"] and len(projects.pick("studio",["studio-3"]))==4 and len(projects.pick("dispatch",None))==4
try: projects.pick("dispatch",["9"]); raise AssertionError("принята задача 9")
except SystemExit: pass
print("ок")
