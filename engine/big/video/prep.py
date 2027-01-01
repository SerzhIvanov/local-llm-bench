"""Создаёт исходники для монтажа: python3 prep.py папка. Нужен ffmpeg."""
import os,subprocess,sys
from concurrent.futures import ThreadPoolExecutor
COL={1:"C0392B",2:"2471A3",3:"1E8449",4:"D68910",5:"7D3C98",6:"17A589"}; TONE={1:1000,2:1400,3:1800,4:2300,5:2900,6:3600}
SUBS="1\n00:00:04,500 --> 00:00:07,500\nМы вышли ещё затемно\n\n2\n00:00:08,500 --> 00:00:12,000\nи к восьми были на перевале\n\n3\n00:00:18,500 --> 00:00:21,500\nдальше только вниз\n"
def ff(*a): subprocess.run(["ffmpeg","-v","error","-y","-threads","2",*a],check=True)
def clip(d,i):
    v=f"color=c=0x{COL[i]}:s=640x360:r=25:d=8,drawbox=x='mod(t*60,560)':y=60:w=80:h=60:color=0x303030:t=fill,noise=alls=8:allf=t"+(",drawbox=x=0:y=0:w=640:h=360:color=black:t=fill:enable='between(t,2,3.5)'" if i==3 else "")
    ff("-f","lavfi","-i",v,"-f","lavfi","-i",f"sine=f={TONE[i]}:r=48000:d=8,volume=6dB","-c:v","libx264","-preset","veryfast","-pix_fmt","yuv420p","-c:a","aac","-shortest",f"{d}/clips/clip{i}.mp4")
def run(d):
    os.makedirs(d+"/clips",exist_ok=True)
    with ThreadPoolExecutor(2) as ex: list(ex.map(lambda i:clip(d,i),COL))
    ff("-f","lavfi","-i","sine=f=220:r=48000:d=40","-f","lavfi","-i","sine=f=330:r=48000:d=40","-filter_complex","[0][1]amix=2,volume=6dB",d+"/music.wav"); open(d+"/subs.srt","w",encoding="utf-8").write(SUBS)
if __name__=="__main__": run(sys.argv[1])
