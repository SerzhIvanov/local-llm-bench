"""Скорость через потоковый API: чтение запроса (префил), генерация, несколько запросов сразу. Уникальное начало запроса не даёт кэшу испортить замер."""
import json,random,time,uuid
from concurrent.futures import ThreadPoolExecutor
WORDS="река город письмо число станция дерево окно вечер дорога книга мост завод ветер карта берег замок сахар поезд лампа камень".split()
def text(n,seed): r=random.Random(seed); return " ".join(r.choice(WORDS)+str(r.randint(0,99)) for _ in range(n))
def stream(m,prompt,mt):
    body={"model":m.id,"messages":[{"role":"user","content":prompt}],"max_tokens":mt,"stream":True,"stream_options":{"include_usage":True},**m.fast}; t=time.time(); first=last=None; u={}
    for l in m.req("/chat/completions",body,3600):
        l=l.strip()
        if not l.startswith(b"data:") or l.endswith(b"[DONE]"): continue
        d=json.loads(l[5:]); u=d.get("usage") or u
        for c in d.get("choices") or []:
            x=c.get("delta") or {}
            if x.get("content") or x.get("reasoning_content") or x.get("reasoning"): last=time.time(); first=first or last
    if first is None: raise RuntimeError("сервер не прислал ни одного токена")
    return dict(ttft=first-t,gen=last-first,total=last-t,inp=u.get("prompt_tokens"),out=u.get("completion_tokens"))
def run(m,lengths,save):
    m.id; stream(m,"Привет",8); R=dict(prefill=[],parallel=[])
    probe=stream(m,uuid.uuid4().hex+" "+text(400,1),8); per=(probe["inp"] or 1200)/400
    for n in lengths:
        r=stream(m,uuid.uuid4().hex+" "+text(int(n/per),n)+"\n\nНапиши связный рассказ о ночном поезде, не меньше 400 слов.",400); k=r["inp"] or n
        x=dict(prompt=k,ttft_s=round(r["ttft"],2),prefill_tps=round(k/r["ttft"]),decode_tps=round(((r["out"] or 1)-1)/r["gen"],1) if r["gen"]>0 else None); R["prefill"].append(x); print(f"вход {k}: до первого токена {x['ttft_s']} с, префил {x['prefill_tps']} ток/с, генерация {x['decode_tps']} ток/с",flush=True)
    for p in (1,2,4,8):
        t=time.time()
        with ThreadPoolExecutor(p) as ex: a=list(ex.map(lambda i:stream(m,f"{uuid.uuid4().hex} Напиши рассказ №{i} о маяке, не меньше 300 слов.",300),range(p)))
        w=time.time()-t; x=dict(requests=p,total_tps=round(sum(q["out"] or 0 for q in a)/w,1),worst_ttft_s=round(max(q["ttft"] for q in a),2)); R["parallel"].append(x); print(f"{p} запросов сразу: вместе {x['total_tps']} ток/с, самый долгий старт {x['worst_ttft_s']} с",flush=True)
    save(R)
