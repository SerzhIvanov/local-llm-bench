"""Простая запись .xlsx без библиотек: несколько листов, объединённые ячейки, скрытые строки и листы, формулы с готовым значением."""
import zipfile
from xml.sax.saxutils import escape
def col(i):
    s=""; i+=1
    while i: i,r=divmod(i-1,26); s=chr(65+r)+s
    return s
class Sheet:
    def __init__(s,name,hidden=False): s.name=name; s.hidden=hidden; s.c={}; s.m=[]; s.hr=set()
    def put(s,r,c,v,rs=1,cs=1):
        s.c[r,c]=v
        if rs*cs>1: s.m.append(f"{col(c)}{r+1}:{col(c+cs-1)}{r+rs}")
    def row(s,r,vals,c=0): [s.put(r,c+i,v) for i,v in enumerate(vals) if v is not None]
def cell(r,c,v):
    a=f'{col(c)}{r+1}'
    if isinstance(v,tuple): f,x=v; return f'<c r="{a}" t="e"><f>{escape(f)}</f><v>{x}</v></c>' if str(x).startswith("#") else f'<c r="{a}"><f>{escape(f)}</f><v>{x}</v></c>'
    if isinstance(v,(int,float)): return f'<c r="{a}"><v>{v}</v></c>'
    return f'<c r="{a}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>'
def save(path,sheets):
    X='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'; NS='xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'; R="http://schemas.openxmlformats.org/officeDocument/2006/relationships"; PR="http://schemas.openxmlformats.org/package/2006/relationships"
    with zipfile.ZipFile(path,"w",zipfile.ZIP_DEFLATED) as z:
        w=lambda n,t:z.writestr(zipfile.ZipInfo(n,(2026,12,1,0,0,0)),t)
        w("[Content_Types].xml",X+'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'+"".join(f'<Override PartName="/xl/worksheets/sheet{i+1}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(len(sheets)))+"</Types>")
        w("_rels/.rels",X+f'<Relationships xmlns="{PR}"><Relationship Id="rId1" Type="{R}/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        w("xl/workbook.xml",X+f'<workbook {NS} xmlns:r="{R}"><sheets>'+"".join(f'<sheet name="{escape(s.name)}" sheetId="{i+1}"{" state=\"hidden\"" if s.hidden else ""} r:id="rId{i+1}"/>' for i,s in enumerate(sheets))+"</sheets></workbook>")
        w("xl/_rels/workbook.xml.rels",X+f'<Relationships xmlns="{PR}">'+"".join(f'<Relationship Id="rId{i+1}" Type="{R}/worksheet" Target="worksheets/sheet{i+1}.xml"/>' for i in range(len(sheets)))+"</Relationships>")
        for i,s in enumerate(sheets):
            rows={}
            for (r,c),v in s.c.items(): rows.setdefault(r,{})[c]=v
            w(f"xl/worksheets/sheet{i+1}.xml",X+f"<worksheet {NS}><sheetData>"+"".join(f'<row r="{r+1}"{" hidden=\"1\"" if r in s.hr else ""}>'+"".join(cell(r,c,v) for c,v in sorted(rows[r].items()))+"</row>" for r in sorted(rows))+"</sheetData>"+(f'<mergeCells count="{len(s.m)}">'+"".join(f'<mergeCell ref="{m}"/>' for m in s.m)+"</mergeCells>" if s.m else "")+"</worksheet>")
