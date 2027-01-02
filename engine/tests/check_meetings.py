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
# созвон про ремонт: обещанное вскользь выписывать можно, отменённое, сделанное и отложенное нельзя
c=next(c for c in M.C if c["id"]=="m_tasks_5"); L=[dict(task=k.split("|")[0].replace("[её]","е"),owner=o,due=d) for o,d,k in M.A["5-studio.txt"]]
can="Поставить инженерную доску в первый зал|Поставить зеркала во второй зал|Доставить и закрепить деревянные станки|Оплатить оставшиеся 30% при доставке доски|Доделать плитку в женской раздевалке|Перенести дату открытия на 30 января|Уложить инженерную доску и покрыть лаком|Перенести обе розетки|Установить наружные блоки кондиционеров".split("|")
no="Уложить ламинат в первом зале|Сделать выкрасы зелёного для ресепшена|Заказать вывеску на вход|Сделать стену с фотографиями выпускников|Скинуть акт пожарного инспектора|Купить шкафчики|Провести линию под фены|Открыть школу 16 января|Купить паркет".split("|")
q=lambda x:full(c["check"](json.dumps(L+[dict(task=x,owner="Егор",due=None)],ensure_ascii=False))); e=[x for x in can if not q(x)]+[x for x in no if q(x)]; bad+=bool(e); print("ПЛОХО" if e else "ок  ","созвон 5: можно выписать",len(can),"поручений, нельзя",len(no),e)
# созвон про склад: вызвать монтажников и проверить страховку можно выписать отдельно, аренду погрузчика и торт нельзя
c=next(c for c in M.C if c["id"]=="m_tasks_4"); L=[dict(task=k.split("|")[0],owner=o,due=d) for o,d,k in M.A["4-warehouse.txt"]]
can="Заказать монтажников для Wi-Fi после плана|Вызвать монтажников|Проверить страховку груза в договоре|Проверить страхование груза у «Вектора»".split("|"); no="Арендовать погрузчик|Купить торт|Монтажники: 31 тысяча|Купить куртки|Вывезти мусор|Завести зону «карантин»".split("|")
e=[x for x in can if not q(x)]+[x for x in no if q(x)]; bad+=bool(e); print("ПЛОХО" if e else "ок  ","созвон 4: можно выписать",len(can),"поручений, нельзя",len(no),e)
ANS=json.load(open(os.path.dirname(os.path.abspath(__file__))+"/meetings_answers.json",encoding="utf-8")); Q=[c for c in M.C if c["id"].startswith("m_q")]
assert len(Q)==len(ANS),(len(Q),len(ANS))
for c,(good,wrong) in zip(Q,ANS):
    g,w=full(c["check"](good)),full(c["check"](wrong)); bad+=not(g and not w); print("ок  " if g and not w else "ПЛОХО",c["id"],c["prompt"].split("разговору: ")[1][:70],"" if g and not w else (good,wrong,g,w))
sys.exit(bool(bad))
