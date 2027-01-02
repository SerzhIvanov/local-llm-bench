"""Какие уровни рассуждений различает сервер: python3 engine/tools/levels.py http://127.0.0.1:8000/v1 [имя модели]
Одинаковые строки у двух названий значат, что сервер подменяет один уровень другим. Какие уровни знает сама модель, написано в её chat_template.jinja."""
import concurrent.futures,json,sys,urllib.error,urllib.request
NAMES=[None,"none","off","minimal","low","medium","high","xhigh","max"]
Q="В коробке 3 красных и 5 синих шаров. Наугад достают 2. Какова вероятность, что оба синие? Ответь дробью."
def ask(url,model,level):
    b=dict(model=model,messages=[dict(role="user",content=Q)],max_tokens=8000,temperature=0,**({"reasoning_effort":level} if level else {}))
    try: d=json.load(urllib.request.urlopen(urllib.request.Request(url+"/chat/completions",json.dumps(b).encode(),{"content-type":"application/json"}),timeout=300))
    except urllib.error.HTTPError as e: return "отказ: "+e.read().decode(errors="replace")[:200].replace("\n"," ")
    except Exception as e: return f"сбой: {e!r}"[:200]
    m=d["choices"][0]["message"]; u=d.get("usage") or {}; return f"запрос {u.get('prompt_tokens','?')} ток., ответ {u.get('completion_tokens','?')} ток., рассуждение {len(m.get('reasoning_content') or m.get('reasoning') or '')} знаков"
if __name__=="__main__":
    if len(sys.argv)<2: raise SystemExit(__doc__)
    url=sys.argv[1].rstrip("/"); model=sys.argv[2] if len(sys.argv)>2 else json.load(urllib.request.urlopen(url+"/models",timeout=30))["data"][0]["id"]; print(model)
    with concurrent.futures.ThreadPoolExecutor(3) as p:
        for n,r in zip(NAMES,p.map(lambda n:ask(url,model,n),NAMES)): print(f"{n or 'не указан':10}{r}",flush=True)
