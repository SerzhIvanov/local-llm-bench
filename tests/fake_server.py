"""Поддельная модель для проверки запуска без настоящей модели. Разовым вопросам отвечает заготовкой, агенту велит создать файл и закончить."""
import http.server,json,sys
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s,*a): pass
    def do_GET(s): s.out(json.dumps({"data":[{"id":"fake-model"}]}).encode())
    def out(s,b,t="application/json"): s.send_response(200); s.send_header("Content-Type",t); s.send_header("Content-Length",str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_POST(s):
        d=json.loads(s.rfile.read(int(s.headers["Content-Length"]))); u=dict(prompt_tokens=100,completion_tokens=20,total_tokens=120); tools={t["function"]["name"] for t in d.get("tools") or []}; done=any(m["role"]=="tool" for m in d["messages"])
        m={"role":"assistant","content":"Готово."}; fin="stop"
        if "write_file" in tools and not done:
            import re
            w=re.search(r"(/[^\s\"'`]*?/work)\b",json.dumps(d["messages"],ensure_ascii=False)); m={"role":"assistant","content":None,"tool_calls":[{"index":0,"id":"c1","type":"function","function":{"name":"write_file","arguments":json.dumps({"file_path":(w[1] if w else "/tmp")+"/index.html","content":"<h1>Проба</h1>"})}}]}; fin="tool_calls"
        if not d.get("stream"): return s.out(json.dumps({"id":"x","object":"chat.completion","created":1,"model":"fake-model","choices":[{"index":0,"message":m,"finish_reason":fin}],"usage":u}).encode())
        c=lambda x:"data: "+json.dumps({"id":"x","object":"chat.completion.chunk","created":1,"model":"fake-model",**x})+"\n\n"
        s.out((c({"choices":[{"index":0,"delta":m,"finish_reason":None}]})+c({"choices":[{"index":0,"delta":{"content":" Конец."} if fin=="stop" else {},"finish_reason":fin}]})+(c({"choices":[],"usage":u}) if (d.get("stream_options") or {}).get("include_usage") else "")+"data: [DONE]\n\n").encode(),"text/event-stream")
http.server.ThreadingHTTPServer(("127.0.0.1",int(sys.argv[1])),S).serve_forever()
