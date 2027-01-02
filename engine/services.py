"""Учебный магазин и Chrome для агента. Запускаются на время теста и только если порты свободны."""
import os,shutil,signal,socket,subprocess,sys,tempfile,time
from harness import CHROME,SHOP,H
class Services:
    def __init__(s,shop=True): s.shop=shop; s.p=[]; s.d=None
    def __enter__(s):
        for name,port in(("Chrome",CHROME),*([("магазин",SHOP)] if s.shop else [])):
            with socket.socket() as k:
                if k.connect_ex(("127.0.0.1",int(port)))==0: raise SystemExit(f"Порт {port} ({name}) занят. Задайте другой через BENCH_CHROME_PORT или BENCH_SHOP_PORT.")
        c=os.environ.get("CHROME") or next((x for x in("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",shutil.which("google-chrome"),shutil.which("chromium")) if x and os.path.exists(x)),None)
        if not c: raise SystemExit("Chrome не найден, задайте путь в CHROME")
        s.d=tempfile.mkdtemp(prefix="bench-chrome-"); q=dict(stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True)
        s.p.append(subprocess.Popen([c,"--headless=new","--remote-debugging-port="+CHROME,"--user-data-dir="+s.d,"--no-first-run","--mute-audio","--enable-unsafe-swiftshader","--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost","about:blank"],**q))
        if s.shop: s.p.append(subprocess.Popen([sys.executable,H+"/shop.py",SHOP],**q))
        for port in[CHROME]+([SHOP] if s.shop else []):
            for _ in range(100):
                with socket.socket() as k:
                    if k.connect_ex(("127.0.0.1",int(port)))==0: break
                time.sleep(.1)
            else: s.__exit__(); raise SystemExit(f"Порт {port} так и не открылся")
        return s
    def __exit__(s,*a):
        for p in s.p:
            try: os.killpg(p.pid,signal.SIGKILL)
            except ProcessLookupError: pass
            except PermissionError: p.kill()  # macOS так отвечает, если часть группы Chrome уже завершается; следующий процесс всё равно надо закрыть
            p.wait()
        shutil.rmtree(s.d,ignore_errors=True)
