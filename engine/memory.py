"""Память сервера модели, пока он решает задания: средняя и максимальная. Только macOS и только если сервер на этом же компьютере."""
import ctypes,subprocess,sys,threading,urllib.parse
def footprint(pid):
    """Physical footprint процесса в байтах, вместе с памятью GPU: то же число, что «Память» в Мониторинге системы"""
    b=(ctypes.c_uint64*64)()
    return b[9] if LIB.proc_pid_rusage(pid,4,ctypes.byref(b))==0 else None  # 2 слова uuid, затем 8-е поле rusage_info
LIB=ctypes.CDLL("/usr/lib/libproc.dylib") if sys.platform=="darwin" else None
def out(*a): return subprocess.run(a,capture_output=True,text=True).stdout
def tree(port):
    """процесс, который слушает порт, и все его дочерние: движок часто работает отдельным процессом"""
    P={int(x) for x in out("/usr/sbin/lsof","-nP","-t",f"-iTCP:{port}","-sTCP:LISTEN").split()}; C=[tuple(map(int,l.split())) for l in out("/bin/ps","-axo","pid=,ppid=").splitlines()]
    while n:={p for p,q in C if q in P and p not in P}: P|=n
    return P
class Meter:
    def __init__(s,url,every=1.0):
        u=urllib.parse.urlsplit(url); s.every=every; s.sum=s.max=s.n=s.first=0; s.stop=threading.Event(); s.t=None
        s.port=u.port or (443 if u.scheme=="https" else 80) if LIB and u.hostname in("127.0.0.1","localhost","::1") else None
    def loop(s):
        i=0
        while not s.stop.is_set():
            try:
                if i%15==0: P=tree(s.port)  # состав процессов меняется редко
                v=[x for p in P if (x:=footprint(p))]
                if v: t=sum(v); s.first=s.first or t; s.sum+=t; s.n+=1; s.max=max(s.max,t)
            except Exception: pass
            i+=1; s.stop.wait(s.every)
    def __enter__(s):
        if s.port: s.t=threading.Thread(target=s.loop,daemon=True); s.t.start()
        return s
    def __exit__(s,*a):
        s.stop.set()
        if s.t: s.t.join(5)
    def stats(s): return dict(start_gib=round(s.first/2**30,1),avg_gib=round(s.sum/s.n/2**30,1),max_gib=round(s.max/2**30,1),samples=s.n) if s.n else None
