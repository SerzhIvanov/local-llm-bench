"""Изоляция кода, который написала модель. macOS: sandbox-exec. В других системах нужен явный BENCH_NO_SANDBOX=1 (запускайте тогда в контейнере)."""
import os,sys
SBX="/usr/bin/sandbox-exec"
def box(profile):
    if os.path.exists(SBX): return [SBX,"-p",profile]
    if os.environ.get("BENCH_NO_SANDBOX")=="1": return []
    raise SystemExit("Нет sandbox-exec. Запустите в контейнере и задайте BENCH_NO_SANDBOX=1: тесты исполняют код, написанный моделью.")
