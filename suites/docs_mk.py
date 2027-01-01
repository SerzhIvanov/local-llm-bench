import os,random,subprocess,zipfile,sys
from PIL import Image,ImageDraw,ImageFont,ImageFilter
O=sys.argv[1]; T="/System/Library/Fonts/Supplemental/"; F=lambda n,s:ImageFont.truetype(T+n+".ttf",s)
def sheet(no,date,rows,extra,total,part=None,ang=0.7):
    im=Image.new("RGB",(1240,1754),"white"); d=ImageDraw.Draw(im); d.text((90,90),"ООО «Север»   ИНН 7801234567",font=F("Arial",28),fill="#222"); d.text((90,150),f"Счёт на оплату № {no} от {date}"+(f"   (лист {part})" if part else ""),font=F("Arial Bold",38),fill="black"); y=260
    for x,t in((90,"Товар"),(640,"Кол-во"),(800,"Цена"),(980,"Сумма")): d.text((x,y),t,font=F("Arial Bold",28),fill="black")
    for n,q,p in rows:
        y+=62; d.line((90,y-12,1150,y-12),fill="#888"); d.text((90,y),n,font=F("Arial",28),fill="black"); d.text((640,y),str(q),font=F("Arial",28),fill="black"); d.text((800,y),f"{p},00",font=F("Arial",28),fill="black"); d.text((980,y),f"{q*p:,},00".replace(","," ",1) if q*p>999 else f"{q*p},00",font=F("Arial",28),fill="black")
    for t in extra: y+=70; d.text((640,y),t,font=F("Arial",28),fill="black")
    if total: y+=80; d.text((640,y),f"Итого к оплате: {total:,}".replace(","," ")+",00 руб.",font=F("Arial Bold",30),fill="black")
    im=im.rotate(ang,expand=True,fillcolor="#e9e6df",resample=Image.BICUBIC); return Image.blend(im,Image.effect_noise(im.size,20).convert("RGB"),.09).filter(ImageFilter.GaussianBlur(.6))
K,M,Y,C="Кофе зерно, 1 кг","Молоко, 1 л","Сироп, 0,7 л","Стаканы, 100 шт."
sheet("С-311","27.11.2026",[(K,30,1450),(M,120,98),(Y,10,520)],[],60460).save(O+"/счёт 1.pdf",resolution=150)
a=sheet("С-327","04.12.2026",[(K,24,1520),(M,200,98)],["Продолжение на листе 2"],None,"1 из 2",-.6); b=sheet("С-327","04.12.2026",[(C,15,640),(Y,12,540)],["Сумма: 72 160,00","Скидка 5 %: 3 608,00"],68552,"2 из 2",.9); a.save(O+"/скан_0412.pdf",save_all=True,append_images=[b],resolution=150)
sheet("С-335","11.12.2026",[(K,20,1520),(M,90,98),(C,8,640)],[],44340,ang=4).save(O+"/IMG_2214.jpg",quality=80)
h=f"<meta charset=utf-8><style>body{{font:15px Arial}}td{{border:1px solid #999;padding:4px 12px}}</style><h2>Договор поставки № 44 от 01.09.2026</h2><p>Поставщик ООО «Север», покупатель ООО «Утро».</p><p>1. Цены на товар:</p><table><tr><td>{K}<td>1450 руб.<tr><td>{M}<td>98 руб.<tr><td>{Y}<td>520 руб.<tr><td>{C}<td>640 руб.</table><div style='page-break-after:always'></div><p>2. Оплачивается только товар, принятый по журналу приёмки, по ценам договора, действующим на дату счёта.</p><p>3. Если стоимость принятого по счёту товара составляет 60 000 руб. или больше, покупатель получает скидку 5 % от этой стоимости.</p><p>4. Срок оплаты: 14 календарных дней с даты счёта.</p>"
open(O+"/d.html","w").write(h); subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome","--headless=new","--user-data-dir="+O+"/ch","--no-pdf-header-footer","--print-to-pdf="+O+"/договор 44.pdf",O+"/d.html"],capture_output=True,timeout=40)
open(O+"/x.html","w").write(f"<meta charset=utf-8><h3>Дополнительное соглашение № 1 к договору № 44</h3><p>С 01.12.2026 цена на «{K}» составляет 1520 руб. Остальные цены и условия не меняются.</p>"); subprocess.run(["textutil","-convert","docx",O+"/x.html","-output",O+"/допсоглашение.docx"],check=True)
R=[["Счёт","Товар","Принято","Комментарий"],["С-311",K,30,""],["С-311",M,120,""],["С-311",Y,10,""],["С-327",K,22,"2 упаковки порваны, вернули"],["С-327",M,200,""],["С-327",C,15,""],["С-327",Y,12,""],["С-335",K,20,""],["С-335",M,90,""],["С-335",C,8,""]]
SS=sorted({v for r in R for v in r if isinstance(v,str)}); cell=lambda c,r,v:f'<c r="{"ABCD"[c]}{r}"'+(f' t="s"><v>{SS.index(v)}</v></c>' if isinstance(v,str) else f'><v>{v}</v></c>'); X='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'; ns="http://schemas.openxmlformats.org/"
with zipfile.ZipFile(O+"/приёмка.xlsx","w",zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml",X+f'<Types xmlns="{ns}package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/><Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/><Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/></Types>')
    z.writestr("_rels/.rels",X+f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="rId1" Type="{ns}officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
    z.writestr("xl/workbook.xml",X+f'<workbook xmlns="{ns}spreadsheetml/2006/main" xmlns:r="{ns}officeDocument/2006/relationships"><sheets><sheet name="Журнал" sheetId="1" r:id="rId1"/></sheets></workbook>')
    z.writestr("xl/_rels/workbook.xml.rels",X+f'<Relationships xmlns="{ns}package/2006/relationships"><Relationship Id="rId1" Type="{ns}officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/><Relationship Id="rId2" Type="{ns}officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/></Relationships>')
    z.writestr("xl/sharedStrings.xml",X+f'<sst xmlns="{ns}spreadsheetml/2006/main">'+"".join(f"<si><t>{s}</t></si>" for s in SS)+"</sst>")
    z.writestr("xl/worksheets/sheet1.xml",X+f'<worksheet xmlns="{ns}spreadsheetml/2006/main"><sheetData>'+"".join(f'<row r="{i}">'+"".join(cell(c,i,v) for c,v in enumerate(r))+"</row>" for i,r in enumerate(R,1))+"</sheetData></worksheet>")
import shutil
for x in("d.html","x.html"): os.unlink(O+"/"+x)
shutil.rmtree(O+"/ch",ignore_errors=True)
