#!/usr/bin/env python3
"""Тесты локальных моделей. python3 bench.py --help"""
import argparse,contextlib,json,os,random,shutil,subprocess,sys
ROOT=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,ROOT+"/engine"); sys.dont_write_bytecode=True
SUITES={"speed":"скорость: префил, генерация, запросы сразу","basic":"обычные разовые: картинки, тексты, честность, код","hard":"сложные разовые: логика, математика, код без запуска","quick":"32 быстрых решения по сообщениям","tables":"сложные таблицы, уровни 1–5, HTML и картинки","meetings":"созвоны трёх уровней длины: задачи и вопросы","agents":"базовые агентские, 9 задач","agents-hard":"сложные агентские, 5 задач","tables-agent":"таблицы Excel, уровни 6–7","specialists":"аналитик, дежурный, руководитель, техлид","dispatch":"четыре доработки проекта «Диспетчерская»","studio":"бот студии, четыре задачи подряд","big":"большие: игра, сайт со сценами, 3D-комната, презентация, монтаж"}
def oneshots(name):
    if name=="basic": import cases; return cases.C
    if name=="hard": import hardcases; return hardcases.C
    if name=="quick": import hardcases; return hardcases.D
    if name=="tables": import tables; return tables.cases()
    if name=="meetings": import meetings; return meetings.C
def main():
    p=argparse.ArgumentParser(description="Тесты локальных моделей на своих задачах"); s=p.add_subparsers(dest="cmd",required=True); s.add_parser("list",help="какие есть наборы")
    r=s.add_parser("run",help="запустить набор"); r.add_argument("suite",choices=SUITES); r.add_argument("--model",required=True,help="имя из models.json"); r.add_argument("--reps",type=int,default=None); r.add_argument("--only",help="номера задач через запятую"); r.add_argument("--harness",default="qwen"); r.add_argument("--profile",choices=("bare","rules","eyes"),default="rules",help="для big: без правил, с правилами, с правилами и браузером"); r.add_argument("--lengths",default="1000,12000,30000,120000",help="для speed: длины запроса в токенах")
    w=s.add_parser("new",help="создать папку results/МОДЕЛЬ"); w.add_argument("model"); s.add_parser("report",help="собрать таблицы в results/ и проверить их перед публикацией"); g=s.add_parser("blind",help="слепое сравнение больших работ"); g.add_argument("task",choices=("game","site","site3d","slides","video")); g.add_argument("runs",nargs="+",help="папки вида results/МОДЕЛЬ/works/rules"); s.add_parser("selftest",help="проверить проверки на эталонах, модель не нужна")
    a=p.parse_args()
    if a.cmd=="list": [print(f"{k:13} {v}") for k,v in SUITES.items()]; return
    import results
    if a.cmd=="new": results.folder(a.model); return
    if a.cmd=="report": return results.report(SUITES)
    if a.cmd=="blind": return blind(a.task,a.runs)
    if a.cmd=="selftest": sys.exit(subprocess.run([sys.executable,ROOT+"/engine/tests/selftest.py"]).returncode)
    from client import Model
    m=Model(a.model); only=a.only.split(",") if a.only else None; d=results.folder(m.name); tag="" if a.harness=="qwen" else "-"+a.harness; tag+=f"-{a.profile}" if a.suite=="big" else ""; f=f"{d}/data/{a.suite}{tag}{'-part' if only else ''}.json"
    import memory
    put=results.saver(m,a.suite,f); mem=memory.Meter(m.url).__enter__(); save=lambda x:put({**x,"memory":mem.stats()})
    n=a.suite; c=oneshots(n)
    if c is not None:
        import oneshot
        c=[x for x in c if not only or x["id"] in only]
        if not c: raise SystemExit("Таких задач нет")
        oneshot.run(m,c,a.reps or (1 if n=="tables" else 3),save)
    elif n=="speed":
        import speed; speed.run(m,[int(x) for x in a.lengths.split(",")],save)
    elif n in("dispatch","studio"):
        import projects; projects.run(m,n,a.reps or 1,save,a.harness,only)
    elif n=="big":
        import bigtasks,services
        with services.Services(shop=False) if a.profile=="eyes" else contextlib.nullcontext(): bigtasks.run(m,a.reps or 1,save,a.harness,only,a.profile,f"{d}/works/{tag[1:]}")
    else:
        import harness
        if n=="agents": from scen import S
        elif n=="agents-hard": from hard_agents import S
        elif n=="tables-agent": from tables_xlsx import S
        else: from specialists import O as S
        if only and (bad:=set(only)-set(S)): raise SystemExit("Нет задач: "+", ".join(bad))
        need=any(S[k].get("browser") for k in only or S); L=dict(limit=1800,turns=200) if n!="agents" else {}
        if need: import services
        with services.Services() if need else contextlib.nullcontext(): harness.scenarios(m,S,a.reps or (2 if n=="specialists" else 3),save,a.harness,only,rules=harness.RULES if n=="specialists" else None,**L)
    print("сохранено:",os.path.relpath(f,ROOT))
def blind(task,runs):
    L="ABCDEFGH"; o=f"{ROOT}/blind/{task}"; shutil.rmtree(o,ignore_errors=True); os.makedirs(o); random.shuffle(runs)
    if len(runs)>len(L): raise SystemExit("Не больше восьми работ")
    for l,r in zip(L,runs):
        s=r if os.path.isdir(r+"/work") else f"{r}/{task}-0"
        if not os.path.isdir(s+"/work"): raise SystemExit(f"Нет работы в {r}")
        shutil.copytree(s+"/work",f"{o}/{l}",symlinks=True)
        if os.path.isdir(s+"/shots"): shutil.copytree(s+"/shots",f"{o}/{l}-shots")
    json.dump(dict(zip(L,runs)),open(f"{ROOT}/blind/{task}-key.json","w"),ensure_ascii=False,indent=1); q=json.dumps
    CR=dict(game=["Мир, свет и материалы","Движение и отклик","Понятно без объяснений","Интересно играть","Звук, история, финал"],site=["Характер и рисунок","Сцены при прокрутке","Плавность и переходы","Программа и телефон"],site3d=["Свет и материалы","Молния, иней, ткань","Движение и отклик","Композиция кадра"],slides=["Ведёт к решению","Диаграммы понятны","Единый стиль","Не перегружено"],video=["Склейки и ритм","Титры и субтитры","Звук","Цельность"])[task]
    H="".join(f"<section><h2>{l}</h2>"+(f'<p><a href="{l}/index.html" target=_blank>Открыть работу</a></p>' if os.path.exists(f"{o}/{l}/index.html") else "".join(f'<p><a href="{l}/{f}">{f}</a></p>' for f in("deck.pptx","final.mp4") if os.path.exists(f"{o}/{l}/{f}")))+"".join(f'<img src="{l}-shots/{f}" alt="">' for f in (sorted(os.listdir(f"{o}/{l}-shots")) if os.path.isdir(f"{o}/{l}-shots") else []) if f.endswith((".png",".jpg")))+"".join(f'<label>{c} <input type=range min=1 max=5 value=3 data-k="{l}|{c}"><output>3</output></label>' for c in CR)+"</section>" for l,_ in zip(L,runs))
    open(o+"/index.html","w",encoding="utf-8").write("<!doctype html><html lang=ru><meta charset=utf-8><title>Слепое сравнение</title><style>body{font:16px system-ui;margin:24px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:24px}img{width:100%;margin:6px 0;border:1px solid #ccc}label{display:flex;gap:8px;align-items:center;margin:6px 0}input{flex:1}</style><h1>Слепое сравнение: "+task+"</h1><p>Оцените каждую работу от 1 до 5. Кто что сделал, записано в файле с ключом рядом с папкой: откройте его после оценки.</p><main>"+H+"</main><pre id=o></pre><script>const s=()=>{const r={};document.querySelectorAll('input').forEach(e=>{e.nextElementSibling.value=e.value;const [l]=e.dataset.k.split('|');r[l]=(r[l]||0)+ +e.value});o.textContent='Сумма: '+Object.entries(r).map(x=>x.join(' ')).join(', ')};oninput=s;s()</script></html>")
    print(f"Запустите python3 -m http.server 8899 --directory blind/{task} и откройте http://localhost:8899 (сайты не работают, если открыть файл напрямую). Ключ: blind/{task}-key.json, до оценки не смотрите.")
if __name__=="__main__": main()
