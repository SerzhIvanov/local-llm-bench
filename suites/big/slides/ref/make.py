"""Минимальная верная презентация, нужна только для проверки самой проверки. python3 make.py папка"""
import csv,json,sys
from pptx import Presentation
from pptx.util import Inches,Pt
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE as X
d=sys.argv[1]; R=list(csv.DictReader(open(d+"/sales.csv"))); I=int; Q=sorted({x["quarter"] for x in R}); C=list(dict.fromkeys(x["city"] for x in R)); rev=sum(I(x["revenue"]) for x in R); cost=sum(I(x["costs"]) for x in R); S=lambda k,f:sum(I(x[k]) for x in R if f(x)); f=lambda v:f"{v:,}".replace(","," ")
p=Presentation(); p.slide_width=Inches(13.333); p.slide_height=Inches(7.5); m=round(100*(rev-cost)/rev,1)
def slide(t,b,ch=None):
    s=p.slides.add_slide(p.slide_layouts[5]); s.shapes.title.text=t; s.shapes.title.left=Inches(.6); s.shapes.title.top=Inches(.3); s.shapes.title.width=Inches(12); s.shapes.title.height=Inches(1.2); s.shapes.title.text_frame.paragraphs[0].runs[0].font.size=Pt(28)
    x=s.shapes.add_textbox(Inches(.6),Inches(1.7),Inches(12),Inches(1)); x.text_frame.text=b; x.text_frame.paragraphs[0].runs[0].font.size=Pt(18); s.notes_slide.notes_text_frame.text="Рассказать вывод и пояснить, откуда взялись числа: "+t
    if ch: c=CategoryChartData(); c.categories=ch[0]; [c.add_series(n,v) for n,v in ch[1]]; s.shapes.add_chart(ch[2],Inches(.6),Inches(2.8),Inches(12),Inches(4.4),c)
slide("Год прибыльный, просим открыть две кофейни","Сеть «Полдень», совет директоров"); slide(f"Выручка {f(rev)} тыс. ₽, прибыль {f(rev-cost)} тыс. ₽",f"Рентабельность {str(m).replace('.',',')} %")
slide("Выручка росла каждый квартал подряд","тыс. ₽",(Q,[("Выручка",[S("revenue",lambda x:x["quarter"]==q) for q in Q])],X.COLUMN_CLUSTERED)); slide("Прибыль делает в основном один город","тыс. ₽",(C,[("Прибыль",[S("revenue",lambda x:x["city"]==c)-S("costs",lambda x:x["city"]==c) for c in C])],X.BAR_CLUSTERED))
slide("Затраты растут вместе с выручкой","тыс. ₽",(Q,[("Затраты",[S("costs",lambda x:x["quarter"]==q) for q in Q])],X.LINE)); slide("Обещания прошлого совета выполнены не все","Сверка по четырём пунктам"); slide("Гости довольны, но ждут в очереди","Опрос 400 гостей")
slide("Просим утвердить две кофейни в Казани","12,8 млн ₽ своих денег, окупаемость 16 месяцев. Риск: нет управляющих"); p.save(d+"/deck.pptx")
G=[I(x["score"]) for x in csv.DictReader(open(d+"/survey.csv"))]; json.dump(dict(revenue=rev,profit=rev-cost,margin_pct=m,best_city="Казань",payback_months=16,promises_kept=sum([rev>=180000,any(I(x["revenue"])>I(x["costs"]) for x in R if x["city"]=="Омск"),cost/rev<=.8,sum(G)/400>=4.3])),open(d+"/numbers.json","w"),ensure_ascii=False)
