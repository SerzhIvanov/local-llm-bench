"""Настройки моделей (models.json) и запросы к OpenAI-совместимому серверу."""
import base64,json,os,time,urllib.error,urllib.request
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); ASSETS=os.path.join(ROOT,"suites","assets")
class Model:
    def __init__(s,name,path=None):
        f=path or os.path.join(ROOT,"models.json")
        if not os.path.exists(f): raise SystemExit(f"Нет {f}. Скопируйте models.example.json в models.json и впишите адрес своего сервера.")
        d=json.load(open(f,encoding="utf-8"))
        if name not in d: raise SystemExit(f"Модели {name} нет в {f}. Есть: {', '.join(k for k in d if not k.startswith('_'))}")
        c=d[name]; s.name=name; s.url=c["url"].rstrip("/"); s.key=os.environ.get(c.get("key_env",""),"local"); s.fast=c.get("fast",{}); s.think=c.get("think",{}); s.agent=c.get("agent",{}); s.sees=set(c.get("inputs",["text"])); s.parallel=c.get("parallel",4); s.context=c.get("context",131072); s._id=c.get("model")
        s.op=urllib.request.build_opener(*([urllib.request.ProxyHandler({})] if "127.0.0.1" in s.url or "localhost" in s.url else []))
    def req(s,path,body=None,timeout=900): return s.op.open(urllib.request.Request(s.url+path,None if body is None else json.dumps(body).encode(),{"Content-Type":"application/json","Authorization":"Bearer "+s.key}),timeout=timeout)
    @property
    def id(s):
        if not s._id: s._id=json.loads(s.req("/models",timeout=15).read())["data"][0]["id"]
        return s._id
    def ask(s,content,mode="think",max_tokens=8000,timeout=2400):
        t=time.time(); body={"model":s.id,"messages":[{"role":"user","content":content}],"max_tokens":max_tokens,**(s.fast if mode=="fast" else s.think)}
        try: d=json.loads(s.req("/chat/completions",body,timeout).read())
        except urllib.error.HTTPError as e: return {"error":f"HTTP {e.code}: "+e.read().decode(errors="replace")[:300],"s":time.time()-t}
        except Exception as e: return {"error":repr(e)[:300],"s":time.time()-t}
        c=d["choices"][0]; m=c["message"]; return {"text":m.get("content") or "","fin":c.get("finish_reason"),"usage":d.get("usage") or {},"s":time.time()-t}
MIME=dict(jpg="image/jpeg",png="image/png",pdf="application/pdf",mp4="video/mp4")
def kind(f): return {"pdf":"pdf","mp4":"video"}.get(f.rsplit(".",1)[1],"image")
def part(f):
    e=f.rsplit(".",1)[1]; u=f"data:{MIME[e]};base64,"+base64.b64encode(open(os.path.join(ASSETS,f),"rb").read()).decode(); k=kind(f)
    return {"type":"file","file":{"filename":f,"file_data":u}} if k=="pdf" else {"type":"video_url","video_url":{"url":u}} if k=="video" else {"type":"image_url","image_url":{"url":u}}
