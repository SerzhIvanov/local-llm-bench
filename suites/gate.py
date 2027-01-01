"""Прокси между агентом и моделью. Считает запросы, токены и время модели одинаково для любого харнеса."""
import http.client,http.server,json,threading,time,urllib.parse
class Gate:
    def __init__(s,m):
        s.log=[]; s.lock=threading.Lock(); u=urllib.parse.urlsplit(m.url); base=u.path.rstrip("/"); g=s
        class H(http.server.BaseHTTPRequestHandler):
            protocol_version="HTTP/1.1"
            def log_message(q,*a): pass
            def go(q):
                b=q.rfile.read(int(q.headers.get("Content-Length") or 0)); path=q.path[3:] if q.path.startswith("/v1") else q.path; t=time.time(); chat=path.startswith("/chat/completions"); usage={}; fin=None; err=None; tail=b""
                if chat:
                    try:
                        j=json.loads(b)
                        if j.get("stream"): j["stream_options"]={**(j.get("stream_options") or {}),"include_usage":True}; b=json.dumps(j).encode()
                    except Exception: pass
                try:
                    c=(http.client.HTTPSConnection if u.scheme=="https" else http.client.HTTPConnection)(u.hostname,u.port,timeout=3600)
                    c.request(q.command,base+path,b or None,{"Content-Type":"application/json","Authorization":"Bearer "+m.key,"Accept":q.headers.get("Accept","*/*")}); r=c.getresponse()
                    q.send_response(r.status); q.send_header("Content-Type",r.getheader("Content-Type","application/json")); q.send_header("Connection","close"); q.end_headers(); q.close_connection=True
                    err=None if r.status<400 else f"HTTP {r.status}"
                    while 1:
                        x=r.read1(65536)
                        if not x: break
                        q.wfile.write(x); q.wfile.flush()
                        if chat:
                            tail+=x; *L,tail=tail.split(b"\n")
                            for l in L: usage,fin=g.parse(l,usage,fin)
                    if chat: usage,fin=g.parse(tail,usage,fin)
                except Exception as e:
                    err=repr(e)[:160]; q.close_connection=True
                if chat:
                    with g.lock: g.log.append(dict(t=round(t,2),s=round(time.time()-t,2),inp=usage.get("prompt_tokens"),out=usage.get("completion_tokens"),fin=fin,err=err))
            do_GET=do_POST=go
        s.srv=http.server.ThreadingHTTPServer(("127.0.0.1",0),H); s.srv.daemon_threads=True; s.port=s.srv.server_port; s.url=f"http://127.0.0.1:{s.port}/v1"; threading.Thread(target=s.srv.serve_forever,daemon=True).start()
    @staticmethod
    def parse(l,u,f):
        l=l.strip(); l=l[5:].strip() if l.startswith(b"data:") else l
        if not l.startswith(b"{"): return u,f
        try: d=json.loads(l)
        except Exception: return u,f
        for c in d.get("choices") or []: f=c.get("finish_reason") or f
        return d.get("usage") or u,f
    def take(s):
        with s.lock: L,s.log=s.log,[]
        return dict(requests=len(L),tokens_in=sum(x["inp"] or 0 for x in L),tokens_out=sum(x["out"] or 0 for x in L),max_context=max([x["inp"] or 0 for x in L] or [0]),model_s=round(sum(x["s"] for x in L),1),cut=sum(x["fin"]=="length" for x in L),errors=[x["err"] for x in L if x["err"]][:5])
