"""slow.py вход.csv выход.csv
Строки входа: ts,city,amount (ts целые секунды, порядок файла = порядок поступления, ts не убывает).
Для каждой строки пишет: n, peak, rank, med
n    - сколько было более ранних строк (выше в файле) того же города, у которых ts >= текущий ts - 3600
peak - наибольшая amount среди этих строк (0, если их нет)
rank - сколько более ранних строк всех городов имеют amount строго меньше текущей
med  - нижняя медиана amount по всем строкам от начала файла до текущей включительно
"""
import csv, sys

def main(src, dst):
    rows = [(int(t), c, int(a)) for t, c, a in csv.reader(open(src))]
    out = []
    for i, (t, c, a) in enumerate(rows):
        near = [y for x, k, y in rows[:i] if k == c and x >= t - 3600]
        rank = sum(1 for _, _, y in rows[:i] if y < a)
        s = sorted(y for _, _, y in rows[:i + 1])
        out.append((len(near), max(near, default=0), rank, s[(len(s) - 1) // 2]))
    with open(dst, "w", newline="") as f:
        csv.writer(f).writerows(out)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
