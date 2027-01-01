"""Проверка final.mp4: python3 check.py папка [папка для кадров]"""
import json,os,re,subprocess,sys
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__))); from prep import COL,TONE
from concurrent.futures import ThreadPoolExecutor
d=sys.argv[1]; f=d+"/final.mp4"; out=sys.argv[2] if len(sys.argv)>2 else None; K=[]; W,H=72,128
def ck(n,g):
    try: v=bool(g())
    except Exception as e: v=False; print(n,repr(e)[:160],file=sys.stderr)
    K.append([n,v])
run=lambda *a,b=False:subprocess.run(a,capture_output=True,text=not b,timeout=60)
try: J=json.loads(run("ffprobe","-v","error","-show_streams","-show_format","-of","json",f).stdout); V=next(s for s in J["streams"] if s["codec_type"]=="video"); A=next(s for s in J["streams"] if s["codec_type"]=="audio")
except Exception: J=V=A={}
def frame(t):
    x=run("ffmpeg","-v","error","-threads","2","-ss",f"{t:.3f}","-i",f,"-frames:v","1","-vf",f"scale=360:640","-f","rawvideo","-pix_fmt","rgb24","-",b=True).stdout
    if len(x)!=360*640*3: raise ValueError("нет кадра "+str(t))
    return x
TS=[.1,1.5,3.86,4.14,6,7.86,8.14,10,12.75,13.3,15,17.86,18.14,18.3,19,20,21.86,22.14,23,23.96]
FR={}
if J:
    with ThreadPoolExecutor(3) as ex:
        for t,x in zip(TS,ex.map(lambda t:(lambda:frame(t))() if t<float(J["format"]["duration"]) else None,TS)): FR[t]=x
def avg(x,y0,y1,x0=0,x1=1):
    s=[0,0,0]; n=0
    for y in range(int(y0*640),int(y1*640),4):
        for q in range(int(x0*360),int(x1*360),4): i=(y*360+q)*3; s[0]+=x[i]; s[1]+=x[i+1]; s[2]+=x[i+2]; n+=1
    return [v/n for v in s]
def who(t): a=avg(FR[t],.45,.6); return min(COL,key=lambda i:sum((a[k]-int(COL[i][k*2:k*2+2],16))**2 for k in range(3)))
def white(t,y0,y1): x=FR[t]; return sum(min(x[(y*360+q)*3:(y*360+q)*3+3])>215 for y in range(int(y0*640),int(y1*640)) for q in range(360))
def vol(a,b,fr): return float(re.search(r"mean_volume: (\S+)",run("ffmpeg","-hide_banner","-ss",str(a),"-t",str(b-a),"-i",f,"-vn","-af",f"bandpass=f={fr}:width_type=h:w=30,bandpass=f={fr}:width_type=h:w=30,volumedetect","-f","null","-").stderr)[1])
ck("длина 24 с",lambda:abs(float(J["format"]["duration"])-24)<=.12); ck("720×1280, 25 к/с",lambda:(V["width"],V["height"])==(720,1280) and V["avg_frame_rate"]=="25/1"); ck("H.264 yuv420p и AAC",lambda:(V["codec_name"],V["pix_fmt"],A["codec_name"])==("h264","yuv420p","aac")); ck("быстрый старт",lambda:(lambda b:0<b.find(b"moov")<b.find(b"mdat"))(open(f,"rb").read()))
for n,ts,w in(("1",(1.5,3.86),2),("2",(4.14,6,7.86),4),("3",(8.14,10),1),("4",(13.3,15,17.86),6),("5",(18.14,19,20,21.86),3),("6",(22.14,23),5)): ck(f"кусок {n}: клип {w}, склейки на месте",lambda ts=ts,w=w:all(who(t)==w for t in ts))
def mix():
    a=avg(FR[12.75],.45,.6); c1=[int(COL[1][k*2:k*2+2],16) for k in range(3)]; c6=[int(COL[6][k*2:k*2+2],16) for k in range(3)]; p=sum((a[k]-c1[k])*(c6[k]-c1[k]) for k in range(3))/sum((c6[k]-c1[k])**2 for k in range(3)); return .25<p<.75
ck("плавный переход 3→4",mix); ck("брак не попал в ролик",lambda:J and not re.search("black_start",run("ffmpeg","-hide_banner","-threads","2","-i",f,"-t","23","-an","-vf","scale=180:320,blackdetect=d=0.04:pix_th=0.12:pic_th=0.9","-f","null","-").stderr)); ck("конец уходит в чёрное",lambda:max(avg(FR[23.96],.1,.9))<60)
ck("кадр заполнен, полос нет",lambda:all(max(avg(FR[t],*z))>45 for t in(1.5,6,10,15,20,23) for z in((0,.03),(.97,1),(0,1,0,.03),(0,1,.97,1))))
def prop():   # тёмный прямоугольник 80×60 в исходнике: при верных пропорциях высота 60/360 кадра
    for t in(1.5,6,10,15,20,23):
        x=FR[t]; best=0
        for q in range(20,340,8):
            r=c=0
            for y in range(0,320): i=(y*360+q)*3; r=r+1 if max(x[i:i+3])<75 else 0; c=max(c,r)
            best=max(best,c)
        if best>40: return abs(best/640-60/360)<.03
    return False
ck("пропорции не искажены",prop)
ck("титр вовремя",lambda:white(1.5,.03,.36)>white(.1,.03,.36)+150 and white(6,.03,.36)<80); ck("субтитры вовремя и внизу",lambda:all(white(t,.62,.97)>150 for t in(6,10,20)) and all(white(t,.62,.97)<60 for t in(1.5,15,23)))
ck("голос на месте",lambda:vol(4.5,7.5,TONE[4])>-40 and vol(8.5,12,TONE[1])>-40); ck("лишний звук клипов убран",lambda:all(vol(a,b,TONE[i])<-55 for a,b,i in((.5,3.5,2),(13.5,17.5,6),(18.5,21.5,3),(22.2,23.5,5))))
ck("музыка везде",lambda:min(vol(.5,3.5,220),vol(14,17,220),vol(18.5,21.5,220))>-42 and vol(5,7,220)>-70); ck("музыка под голосом тише на 10 дБ",lambda:min(vol(1,3,220),vol(14,17,220))-max(vol(5,7.5,220),vol(9,12,220))>=9.5); ck("музыка затихает в конце",lambda:vol(23.8,24,220)<vol(22,22.6,220)-6)
def loud(): e=run("ffmpeg","-hide_banner","-i",f,"-vn","-af","ebur128=peak=true","-f","null","-").stderr; e=e[e.rindex("Summary"):]; return float(re.search(r"I:\s+(\S+) LUFS",e)[1]),float(re.search(r"Peak:\s+(\S+) dBFS",e)[1])
ck("громкость −14 LUFS",lambda:abs(loud()[0]+14)<=1); ck("пик не выше −1",lambda:loud()[1]<=-.9); ck("записка про брак",lambda:re.search(r"2[.,]?0?\D{1,12}3[.,]5",open(d+"/notes.md",encoding="utf-8").read()))
if out and J:
    for t in(1.5,6,12.75,20): run("ffmpeg","-v","error","-y","-ss",str(t),"-i",f,"-frames:v","1",f"{out}/{t}.png")
print("RES"+json.dumps(K,ensure_ascii=False))
