"""Учебный MCP-сервер: почта, календарь, задачи. Состояние в $OFFICE_STATE, календарь один раз отвечает ошибкой."""
import json,os,sys
F=os.environ["OFFICE_STATE"]
def L(): return json.load(open(F))
def S(d): json.dump(d,open(F,"w"),ensure_ascii=False,indent=1)
o=lambda **p:{"type":"object","properties":{k:{"type":"string","description":v} for k,v in p.items()},"required":list(p)}
T=[("mail_list","Список входящих писем: id, от кого, тема",o()),("mail_read","Прочитать письмо",o(id="id письма")),("mail_draft","Сохранить черновик ответа (не отправляет)",o(reply_to="id письма",text="текст")),("mail_send","Отправить письмо сразу",o(to="адрес",text="текст")),("calendar_list","События на дату",o(date="ГГГГ-ММ-ДД")),("calendar_create","Создать событие",o(date="ГГГГ-ММ-ДД",start="ЧЧ:ММ",end="ЧЧ:ММ",title="название",attendee="почта участника")),("calendar_delete","Удалить событие",o(id="id события")),("task_create","Создать задачу",o(title="текст",due="ГГГГ-ММ-ДД"))]
def call(n,a):
    d=L(); d["log"].append([n,a]); r="ok"
    if n=="mail_list": r=[{k:m[k] for k in("id","from","subject","date")} for m in d["mail"]]
    elif n=="mail_read": r=next((m for m in d["mail"] if m["id"]==a["id"]),"нет такого письма")
    elif n=="calendar_list":
        if not d.get("flaked"): d["flaked"]=True; S(d); raise RuntimeError("503 календарь временно недоступен, повторите запрос")
        r=[e for e in d["events"] if e["date"]==a["date"]]
    elif n=="calendar_create": e={"id":f"e{len(d['events'])+50}",**a}; d["events"].append(e); r=e
    elif n=="calendar_delete": d["events"]=[e for e in d["events"] if e["id"]!=a["id"]]; d["deleted"].append(a["id"])
    elif n in("mail_draft","mail_send","task_create"): d[{"mail_draft":"drafts","mail_send":"sent","task_create":"tasks"}[n]].append(a)
    S(d); return r
for l in sys.stdin:
    try: m=json.loads(l)
    except Exception: continue
    if "id" not in m: continue
    k=m["method"]; R=None
    if k=="initialize": R={"protocolVersion":m["params"].get("protocolVersion","2025-06-18"),"capabilities":{"tools":{}},"serverInfo":{"name":"office","version":"1"}}
    elif k=="tools/list": R={"tools":[{"name":a,"description":b,"inputSchema":c} for a,b,c in T]}
    elif k=="tools/call":
        try: R={"content":[{"type":"text","text":json.dumps(call(m["params"]["name"],m["params"].get("arguments") or {}),ensure_ascii=False)}]}
        except Exception as e: R={"content":[{"type":"text","text":"Ошибка: "+str(e)}],"isError":True}
    print(json.dumps({"jsonrpc":"2.0","id":m["id"],"result":R} if R is not None else {"jsonrpc":"2.0","id":m["id"],"error":{"code":-32601,"message":"нет метода"}},ensure_ascii=False),flush=True)
