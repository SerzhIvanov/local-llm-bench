"""Верный монтаж для проверки самой проверки: python3 make.py папка"""
import subprocess,sys
d=sys.argv[1]; C=[(2,1,4),(4,.5,4),(1,2,5),(6,0,5.5),(3,3.75,4),(5,1,2)]; F=[]; I=[]
for k,(i,a,l) in enumerate(C): I+=["-ss",str(a),"-t",str(l),"-i",f"clips/clip{i}.mp4"]; F.append(f"[{k}:v]scale=-2:1280,crop=720:1280,setsar=1,fps=25,settb=1/25,setpts=PTS-STARTPTS[v{k}]")
F+=["[v2][v3]xfade=transition=fade:duration=0.5:offset=4.5,settb=1/25[x]","[v0][v1][x][v4][v5]concat=n=5:v=1:a=0,drawtext=font=Arial:text='Утро в горах':fontsize=72:fontcolor=white:borderw=4:x=(w-tw)/2:y=180:enable='between(t,0.3,3)',subtitles=subs.srt:force_style='FontName=Arial,FontSize=15,Bold=1,Outline=2,MarginV=48',fade=t=out:st=23.5:d=0.5,format=yuv420p[v]",
"[1:a]adelay=4000:all=1,volume=0.6[a]","[2:a]atrim=0:5,afade=t=out:st=4.6:d=0.4,adelay=8000:all=1,volume=0.6[b]","[6:a]atrim=0:24,volume='if(between(t,3.7,13.3),max(0.12,1-min(1,min(t-3.7,13.3-t)/0.3)*0.88),1)':eval=frame,afade=t=out:st=22.6:d=1.4[m]","[m][a][b]amix=3:normalize=0:duration=first,alimiter=limit=0.7[o]"]
def go(g,o): subprocess.run(["ffmpeg","-v","error","-y","-threads","3",*I,"-i","music.wav","-filter_complex",";".join(F).replace("[o]",f",volume={g}dB[o]"),"-map","[v]","-map","[o]","-t","24","-c:v","libx264","-preset","veryfast","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart",o],cwd=d,check=True)
go(0,"_t.mp4"); import re; e=subprocess.run(["ffmpeg","-hide_banner","-i","_t.mp4","-vn","-af","ebur128","-f","null","-"],cwd=d,capture_output=True,text=True).stderr; go(round(-14-float(re.search(r"I:\s+(\S+) LUFS",e[e.rindex("Summary"):])[1]),2),"final.mp4")
open(d+"/notes.md","w").write("В clip3 чёрные кадры с 2,0 до 3,5 с. Взял кусок 3,75–7,75 с.\n")
