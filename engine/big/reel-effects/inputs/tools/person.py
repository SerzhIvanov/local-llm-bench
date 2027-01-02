"""Находит человека в видео.
python3 tools/person.py mask вход.mp4 выход.mp4   чёрно-белая маска того же размера и длины: белое человек, чёрное фон
python3 tools/person.py hand вход.mp4 выход.json  рамка ладони {"x","y","w","h"} в точках для каждого кадра, null если ладони не видно"""
import json,os,subprocess,sys
if len(sys.argv)!=4 or sys.argv[1] not in("mask","hand"): sys.exit(__doc__)
kind,src,dst=sys.argv[1:]; tool=os.path.join(os.path.dirname(os.path.abspath(__file__)),"person")
s=json.loads(subprocess.run(["ffprobe","-v","error","-select_streams","v","-show_streams","-of","json",src],capture_output=True,text=True,check=True).stdout)["streams"][0]
w,h=s["width"],s["height"]; turn=[x.get("rotation",0) for x in s.get("side_data_list",[])]
if any(abs(t)%180==90 for t in turn): w,h=h,w
a=subprocess.Popen(["ffmpeg","-v","error","-i",src,"-f","rawvideo","-pix_fmt","bgra","-"],stdout=subprocess.PIPE); b=subprocess.Popen([tool,kind,str(w),str(h)],stdin=a.stdout,stdout=subprocess.PIPE); a.stdout.close()
if kind=="mask": subprocess.run(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","gray","-s",f"{w}x{h}","-r",s["r_frame_rate"],"-i","-","-an","-c:v","libx264","-crf","10","-pix_fmt","yuv420p",dst],stdin=b.stdout,check=True)
else: json.dump([json.loads(l) for l in b.stdout],open(dst,"w"))
if a.wait() or b.wait(): sys.exit("не получилось прочитать видео")
