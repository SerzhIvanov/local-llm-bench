"""Разовые вопросы: один запрос, автоматическая проверка ответа."""
import time
from concurrent.futures import ThreadPoolExecutor
from client import part,kind
def score(k): return round(sum(bool(v) for _,v in k)/len(k),4) if k else None
def run(m,cases,reps,save):
    skip=[c["id"] for c in cases if {kind(f) for f in c["files"]}-m.sees]; jobs=[(c,i) for c in cases if c["id"] not in skip for i in range(reps)]
    if skip: print("пропущено, модель не принимает такой ввод:",", ".join(skip),flush=True)
    m.id; t=time.time(); R=[]
    def one(a):
        c,i=a; body=[part(f) for f in c["files"]]+[{"type":"text","text":c["prompt"]}] if c["files"] else c["prompt"]
        # запас по длине, чтобы ответ не обрывался на высоких уровнях рассуждений
        r=m.ask(body,c["mode"],c["mt"]+4000 if c["mode"]=="think" else max(c["mt"],16000)); k=[("сервер ответил",False)] if "error" in r else None
        if k is None:
            try: k=c["check"](r["text"])
            except Exception as e: k=[("ответ в нужном виде: "+repr(e)[:80],False)]
        s=score(k); cut=r.get("fin")=="length"
        print(f"{c['id']}#{i} {'-' if s is None else s} {r['s']:.1f}s ток {r.get('usage',{}).get('completion_tokens')} {'ОБОРВАН ' if cut else ''}{r.get('error','')[:120]} {[x for x,v in k if not v] or ''}",flush=True)
        return dict(id=c["id"],group=c["group"],rep=i,score=s,checks=k,s=round(r["s"],2),cut=cut,tokens=r.get("usage",{}).get("completion_tokens"),error=r.get("error"),text=r.get("text",""))
    with ThreadPoolExecutor(m.parallel) as ex: R=list(ex.map(one,jobs))
    save(dict(wall=round(time.time()-t,1),parallel=m.parallel,skipped=skip,res=R))
