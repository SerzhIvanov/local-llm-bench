"""Созвоны: эталонный список задач проходит, испорченный нет; на вопросы верный ответ проходит, чужой нет."""
import json,os,sys
R=os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); sys.path.insert(0,R+"/engine"); sys.dont_write_bytecode=True
import meetings as M
bad=0; full=lambda k:all(v for _,v in k)
W=dict(план="план расстановки")
for c,(f,ref) in zip(M.C,M.A.items()):
    import re
    word=lambda p:re.sub(r"\[(.)[^]]*\]",r"\1",p.split("|")[0]).replace("\\b","").replace("\\","").replace("?","")
    L=[dict(task=word(k),owner=o,due=d) for o,d,k in ref]; t=lambda x:json.dumps(x,ensure_ascii=False)
    r=[full(c["check"](t(L))),not full(c["check"](t(L[1:]))),not full(c["check"](t(L+[dict(task="арендовать слона",owner="Борис",due="2026-12-20")]))),not full(c["check"](t([{**x,"due":"2026-12-01"} for x in L]))),len({(o,d,k) for o,d,k in ref})==len(ref)]
    names=all(o in M.rd(f) for o,_,_ in ref); bad+=not(all(r) and names); print("ок  " if all(r) and names else "ПЛОХО",c["id"],c["group"],len(c["prompt"]),"знаков,",len(ref),"задач",r)
ANS=json.load(open(os.path.dirname(os.path.abspath(__file__))+"/meetings_answers.json",encoding="utf-8")); Q=[c for c in M.C if c["id"].startswith("m_q")]
assert len(Q)==len(ANS),(len(Q),len(ANS))
for c,(good,wrong) in zip(Q,ANS):
    g,w=full(c["check"](good)),full(c["check"](wrong)); bad+=not(g and not w); print("ок  " if g and not w else "ПЛОХО",c["id"],c["prompt"].split("разговору: ")[1][:70],"" if g and not w else (good,wrong,g,w))
sys.exit(bool(bad))
