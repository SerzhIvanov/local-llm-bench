"""Материалы для проверки зрения: картинки, скан PDF, кадры видео. Правильные ответы лежат в cases.py."""
import os,random,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
O=os.path.join(os.path.dirname(os.path.abspath(__file__)),"assets"); os.makedirs(O,exist_ok=True)
S="/System/Library/Fonts/Supplemental/"; R=random.Random(7)
def F(n,s): return ImageFont.truetype(S+n+".ttf",s)
A=lambda s:F("Arial",s); B=lambda s:F("Arial Bold",s); M=lambda s:F("Courier New Bold",s); H=lambda s:F("Bradley Hand Bold",s)
def paper(im,ang,bg):
    im=im.convert("RGB").rotate(ang,expand=True,fillcolor=bg,resample=Image.BICUBIC)
    n=Image.effect_noise(im.size,22).convert("RGB"); return Image.blend(im,n,.10).filter(ImageFilter.GaussianBlur(.7))
def receipt():
    im=Image.new("RGB",(620,1010),"#f6f4ee"); d=ImageDraw.Draw(im); y=30
    def ln(l,r="",f=M(23)):
        nonlocal y; d.text((30,y),l,font=f,fill="#333"); d.text((590-d.textlength(r,font=f),y),r,font=f,fill="#333"); y+=36
    ln("      ООО «СЕВЕРНЫЙ ВЕТЕР»"); ln("      Кофейня на Лесной, 14"); ln("ИНН 7714382905"); ln("Чек № 0847","14.11.2026 09:42"); ln("-"*39)
    for a,b in (("Капучино 0,3   2 x 245,00","490,00"),("Сырники         1 x 390,00","390,00"),("Круассан минд.  3 x 185,00","555,00"),("Сок апельс.     1 x 320,00","320,00"),("Вода б/г        2 x 95,00","190,00")): ln(a,b)
    ln("-"*39); ln("ПОДЫТОГ","1945,00"); ln("СКИДКА 10% (карта гостя)","-194,50"); ln("ИТОГО","1750,50",M(31)); y+=8; ln("В т.ч. НДС 5%","83,36"); ln("Оплата: карта **** 4417","1750,50"); ln("Официант: Марина"); ln("-"*39); ln("      Спасибо за визит!")
    bg=Image.new("RGB",(900,1250),"#7a5b3f"); p=paper(im,-5,"#7a5b3f"); bg.paste(p,(90,70)); bg.save(O+"/receipt.jpg",quality=72)
def invoice():
    pages=[]
    def page(): im=Image.new("RGB",(1240,1754),"#fbfaf6"); return im,ImageDraw.Draw(im)
    im,d=page()
    d.text((90,90),"СЧЁТ НА ОПЛАТУ № СФ-2026/1183 от 02 декабря 2026 г.",font=B(34),fill="#222")
    for i,t in enumerate(("Поставщик: ООО «ТехноСклад», ИНН 5024198837, КПП 502401001","Банк: АО «Региональный», БИК 044525411, р/с 40702810500000012345","Покупатель: ИП Соколова Анна Викторовна, ИНН 503214770961","Договор: № 47-П от 15.09.2026","Оплатить до: 16 декабря 2026 г.")): d.text((90,180+i*46),t,font=A(26),fill="#222")
    X=(90,150,690,810,960,1150); y=470
    def row(c,f):
        nonlocal y
        for x in X: d.line((x,y,x,y+52),fill="#444",width=2)
        d.line((90,y,1150,y),fill="#444",width=2)
        for x,t in zip(X,c): d.text((x+8,y+12),t,font=f,fill="#222")
        y+=52; d.line((90,y,1150,y),fill="#444",width=2)
    row(("№","Товар","Кол-во","Цена","Сумма"),B(23))
    for r in (("1","Стеллаж металлический СТ-200","4","8 450,00","33 800,00"),("2","Полка усиленная 100x40","16","1 120,00","17 920,00"),("3","Тележка гидравлическая 2,5 т","1","41 300,00","41 300,00"),("4","Короб архивный, уп. 10 шт.","12","960,00","11 250,00"),("5","Лента упаковочная, 66 м","30","89,00","2 670,00")): row(r,A(23))
    d.text((640,y+30),"Продолжение на листе 2",font=A(22),fill="#555"); pages.append(paper(im,.8,"#ddd"))
    im,d=page(); d.text((90,90),"Счёт № СФ-2026/1183, лист 2",font=B(28),fill="#222"); y=170
    row(("6","Доставка до склада покупателя","1","4 500,00","4 500,00"),A(23)); row(("7","Монтаж стеллажей","4","1 250,00","5 000,00"),A(23))
    for i,(a,b) in enumerate((("Итого без НДС:","116 440,00"),("НДС 22%:","25 616,80"),("Всего к оплате:","142 056,80"))): d.text((640,y+40+i*46),a,font=B(27),fill="#222"); d.text((960,y+40+i*46),b,font=B(27),fill="#222")
    for i,t in enumerate(("Условия: предоплата 60 %, остаток в течение 5 рабочих дней после монтажа.","При просрочке оплаты пени 0,1 % от суммы за каждый день, но не более 10 %.","Гарантия на стеллажи 24 месяца, на тележку 12 месяцев.")): d.text((90,y+260+i*42),t,font=A(24),fill="#222")
    d.text((90,y+470),"Руководитель ____________ / Громов П. С. /",font=A(26),fill="#222"); pages.append(paper(im,-.6,"#ddd"))
    pages[0].save(O+"/invoice.pdf",save_all=True,append_images=pages[1:],resolution=150)
    for i,p in enumerate(pages,1): p.save(f"{O}/invoice-{i}.png")
def dashboard():
    im=Image.new("RGB",(1400,860),"#fff"); d=ImageDraw.Draw(im); d.text((50,30),"Подписка: выручка и отток, 2026",font=B(34),fill="#222")
    rev=[410,435,470,455,520,560,540,610,480,530,640,690]; ch=[3.1,3.0,2.8,3.4,2.7,2.5,2.9,2.4,6.2,4.1,2.6,2.3]
    mo="Янв Фев Мар Апр Май Июн Июл Авг Сен Окт Ноя Дек".split(); x0,y0=120,740
    for v in range(0,801,200): y=y0-v*.7; d.line((x0,y,1300,y),fill="#ddd"); d.text((60,y-12),str(v),font=A(20),fill="#666")
    for v in range(0,9,2): d.text((1315,y0-v*70-12),f"{v}%",font=A(20),fill="#c0392b")
    pts=[]
    for i,(r,c) in enumerate(zip(rev,ch)):
        x=x0+25+i*97; d.rectangle((x,y0-r*.7,x+58,y0),fill="#3b7dd8"); d.text((x+8,y0+12),mo[i],font=A(21),fill="#333"); pts.append((x+29,y0-c*70))
    d.line(pts,fill="#c0392b",width=5)
    for p in pts: d.ellipse((p[0]-7,p[1]-7,p[0]+7,p[1]+7),fill="#c0392b")
    d.rectangle((60,800,85,825),fill="#3b7dd8"); d.text((95,800),"Выручка, тыс. руб. (левая ось)",font=A(21),fill="#333"); d.line((480,812,520,812),fill="#c0392b",width=5); d.text((530,800),"Отток клиентов, % (правая ось)",font=A(21),fill="#333"); im.save(O+"/dashboard.png")
def phone(): im=Image.new("RGB",(780,1500),"#f4f5f7"); return im,ImageDraw.Draw(im)
def checkout():
    im,d=phone(); d.text((40,40),"9:41",font=B(26),fill="#111"); d.text((270,110),"Оформление",font=B(38),fill="#111")
    for i,(n,q,p) in enumerate((("Наушники Aero 3","1 шт.","7 990 руб."),("Чехол силиконовый","2 шт. × 690 руб.","1 380 руб."),("Кабель USB-C, 2 м","1 шт.","890 руб."))):
        y=200+i*150; d.rounded_rectangle((40,y,740,y+130),20,fill="#fff"); d.rectangle((60,y+20,150,y+110),fill="#cfd8e3"); d.text((175,y+25),n,font=B(28),fill="#111"); d.text((175,y+72),q,font=A(24),fill="#777"); d.text((720-d.textlength(p,font=B(28)),y+48),p,font=B(28),fill="#111")
    d.text((40,680),"Доставка",font=A(28),fill="#333"); d.text((600,680),"Бесплатно",font=A(28),fill="#2a9d4a"); d.text((40,735),"Доставка курьером завтра, 31 ноября, 10:00–14:00",font=A(24),fill="#777")
    d.text((40,800),"Итого",font=B(36),fill="#111"); d.text((520,800),"11 260 руб.",font=B(36),fill="#111")
    d.text((40,900),"E-mail для чека",font=A(26),fill="#333"); d.rounded_rectangle((40,940,740,1020),14,fill="#fff",outline="#2a9d4a",width=3); d.text((65,962),"anna.petrova@mail",font=A(28),fill="#111"); d.text((40,1030),"Адрес указан верно",font=A(22),fill="#2a9d4a")
    d.rounded_rectangle((40,1140,740,1240),24,fill="#d5d9df"); d.text((215,1167),"Оплатить 10 260 руб.",font=B(34),fill="#c3c8cf"); d.text((70,1290),"Нажимая кнопку, вы соглашаетесь с условиями",font=A(24),fill="#777"); im.save(O+"/checkout.png")
def code():
    L='''def paginate(items, page, size=20):
    """Страницы нумеруются с 1."""
    start = page * size
    return items[start:start + size]


def monthly_total(orders, month):
    total = 0
    for o in orders:
        if o["created"].month == month and o["status"] != "cancelled":
            total += o["amount"]
    return total


def test_first_page():
    assert paginate(list(range(50)), 1) == list(range(20))'''.split("\n")
    im=Image.new("RGB",(1300,960),"#1e1e1e"); d=ImageDraw.Draw(im); d.text((30,15),"orders.py — shop-api",font=A(22),fill="#aaa")
    for i,l in enumerate(L): d.text((30,60+i*33),f"{41+i:>3}",font=M(23),fill="#666"); d.text((100,60+i*33),l,font=M(23),fill="#d4d4d4")
    d.rectangle((0,620,1300,960),fill="#111"); 
    for i,(l,c) in enumerate((("$ pytest -q","#ccc"),("F.                                                     [100%]","#e06c75"),("____________________ test_first_page ____________________","#e06c75"),(">   assert paginate(list(range(50)), 1) == list(range(20))","#ddd"),("E   assert [20, 21, 22, 23, 24, 25, ...] == [0, 1, 2, 3, 4, 5, ...]","#e06c75"),("orders.py:56: AssertionError","#ccc"),("1 failed, 1 passed in 0.04s","#e06c75"))): d.text((30,640+i*40),l,font=M(23),fill=c)
    im.save(O+"/code.png")
def board():
    im=Image.new("RGB",(1500,1000),"#eef1ee"); d=ImageDraw.Draw(im); d.text((480,40),"Launch sync  -  Dec 9",font=H(58),fill="#1d3b8b")
    for i,(t,c) in enumerate((("1. Landing copy  ->  Olga, Thu","#222"),("2. Fix login on Safari  ->  Max, TODAY!","#b3261e"),("3. Email 2 400 beta users  ->  Olga, after #2","#222"),("4. Pricing page  ->  Ivan, Mon","#222"),("5. Load test 500 rps  ->  ???","#222"))): d.text((90,170+i*105),t,font=H(50),fill=c)
    y=170+3*105+32; d.line((85,y,830,y+8),fill="#b3261e",width=6); d.text((870,y-34),"moved to Jan",font=H(44),fill="#b3261e"); d.rectangle((900,740,1400,930),outline="#1d3b8b",width=5); d.text((930,765),"Launch: Dec 17",font=H(50),fill="#1d3b8b"); d.text((930,840),"GO only if #2 + #5 ok",font=H(38),fill="#1d3b8b"); paper(im,1.5,"#888").save(O+"/board.jpg",quality=75)
def card(v):
    im=Image.new("RGB",(900,620),"#fff"); d=ImageDraw.Draw(im); a=v==1
    d.text((40,30),"FlatFinder",font=B(34),fill="#1a56db"); d.text((620,36),"Избранное (3)" if a else "Избранное (4)",font=A(26),fill="#333"); d.rounded_rectangle((40,110,430,420),18,fill="#c9d6e8"); d.text((160,245),"фото 1/12" if a else "фото 1/9",font=A(28),fill="#456")
    d.text((470,115),"2-комн., 54 м²",font=B(34),fill="#111"); d.text((470,170),"5/9 этаж, ул. Мира, 21",font=A(26),fill="#444"); d.text((470,230),"68 000 руб./мес." if a else "65 000 руб./мес.",font=B(38),fill="#111"); d.text((470,290),"Залог: 1 месяц",font=A(26),fill="#444")
    if a: d.text((470,335),"Можно с животными",font=A(26),fill="#2a9d4a")
    d.rounded_rectangle((40,470,430,550),16,fill="#1a56db" if a else "#2a9d4a"); d.text((150,490),"Написать",font=B(32),fill="#fff"); d.rounded_rectangle((470,470,860,550),16,outline="#1a56db",width=3); d.text((555,490),"Позвонить",font=B(32),fill="#1a56db"); im.save(f"{O}/card-{v}.png")
def week():
    im=Image.new("RGB",(1300,900),"#fff"); d=ImageDraw.Draw(im); days="Пн 14 Вт 15 Ср 16 Чт 17 Пт 18".split(); days=[" ".join(days[i:i+2]) for i in range(0,10,2)]
    for i,t in enumerate(days): d.text((190+i*220,25),t,font=B(26),fill="#222")
    for h in range(9,19): y=70+(h-9)*80; d.line((100,y,1220,y),fill="#ddd"); d.text((25,y-12),f"{h}:00",font=A(22),fill="#666")
    for i in range(6): d.line((110+i*220,70,110+i*220,790),fill="#ddd")
    for day,a,b,t in ((0,9,10.5,"Планёрка"),(0,11,13,"Демо клиенту"),(0,14,17.5,"Ревью"),(1,9,12,"Обучение"),(1,13,14,"Обед с Олей"),(1,14.5,18,"Разработка"),(2,9.5,11,"Собеседование"),(2,12,13,"Обед"),(2,15.5,18,"Синк команд"),(3,9,13,"Выезд к клиенту"),(3,14,16,"Отчёт"),(3,16.5,18,"1:1"),(4,9,11.5,"Релиз"),(4,12.5,14,"Обед"),(4,15,18,"Ретро")):
        d.rounded_rectangle((116+day*220,72+(a-9)*80,324+day*220,68+(b-9)*80),8,fill="#cfe0ff"); d.text((124+day*220,78+(a-9)*80),t,font=B(20),fill="#123")
    im.save(O+"/week.png")
def seats():
    im=Image.new("RGB",(1100,800),"#fff"); d=ImageDraw.Draw(im); d.rectangle((200,30,900,60),fill="#999"); d.text((500,70),"ЭКРАН",font=B(24),fill="#555"); rows=["1101100111","0110110110","1100011011","1011101101","1111000011","0101101011"]
    for r,s in enumerate(rows):
        d.text((60,135+r*85),f"Ряд {r+1}",font=B(24),fill="#333")
        for c,x in enumerate(s): X=170+c*85; Y=120+r*85; d.rounded_rectangle((X,Y,X+62,Y+60),10,fill="#d64545" if x=="1" else "#3fae5a"); d.text((X+(12 if c==9 else 22),Y+14),str(c+1),font=B(26),fill="#fff")
    d.rectangle((250,680,285,715),fill="#d64545"); d.text((300,682),"занято",font=A(26),fill="#333"); d.rectangle((500,680,535,715),fill="#3fae5a"); d.text((550,682),"свободно",font=A(26),fill="#333"); im.save(O+"/seats.png")
def video():
    os.makedirs(O+"/frames",exist_ok=True); n=0
    st=[("Корзина",["Кроссовки Run 5     6 400 руб."],"6 400 руб.","",""),("Корзина",["Кроссовки Run 5     6 400 руб.","Носки, 3 пары          750 руб."],"7 150 руб.","",""),("Корзина",["Кроссовки Run 5     6 400 руб.","Носки, 3 пары          750 руб."],"7 150 руб.","Промокод: WINTER15",""),("Корзина",["Кроссовки Run 5     6 400 руб.","Носки, 3 пары          750 руб."],"6 077,50 руб.","Промокод: WINTER15","Скидка 15 % применена"),("Оплата",["Карта  •••• 8126"],"6 077,50 руб.","","Обработка платежа…"),("Ошибка",["Банк отклонил платёж","Код: 51, недостаточно средств"],"6 077,50 руб.","","Выбрать другую карту")]
    for t,ls,tot,pr,msg in st:
        for _ in range(24):
            im=Image.new("RGB",(720,960),"#ffecec" if t=="Ошибка" else "#f7f8fa"); d=ImageDraw.Draw(im); d.text((40,40),t,font=B(52),fill="#111")
            for i,l in enumerate(ls): d.text((40,170+i*70),l,font=A(36),fill="#222")
            if pr: d.rectangle((40,430,680,510),outline="#888",width=3); d.text((60,450),pr,font=A(34),fill="#222")
            d.text((40,560),msg,font=B(34),fill="#c0392b" if t=="Ошибка" else "#2a9d4a"); d.text((40,800),"Итого: "+tot,font=B(46),fill="#111"); im.save(f"{O}/frames/{n:04}.png"); n+=1
for f in (receipt,invoice,dashboard,checkout,code,board,week,seats,video): f()
card(1); card(2); print(sorted(os.listdir(O)))
