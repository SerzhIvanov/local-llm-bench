# minisql.py

Модуль `minisql.py`, только стандартная библиотека, модуль sqlite3 использовать нельзя.

`DB().execute(sql) -> list[tuple]`: выполняет одну команду, для SELECT возвращает строки, для остальных пустой список. Значения: int, float, str, None. Во всём, что ниже не оговорено, поведение и результат такие же, как у SQLite.

- `CREATE TABLE t(a INTEGER, b TEXT, c REAL)`, `INSERT INTO t[(колонки)] VALUES (...), (...)`, `UPDATE ... SET ... WHERE`, `DELETE FROM ... WHERE`
- SELECT: выражения, псевдонимы (AS и без него), `*`, `t.*`, DISTINCT, WHERE, GROUP BY, HAVING, ORDER BY (выражение, псевдоним, номер колонки, ASC/DESC), LIMIT/OFFSET
- JOIN ... ON, LEFT JOIN ... ON, несколько соединений, соединение таблицы с собой, подзапрос в FROM
- Операторы: `+ - * / %`, `||`, сравнения `= == != <> < <= > >=`, AND, OR, NOT, `IS [NOT] NULL`, `[NOT] IN (список или подзапрос)`, `[NOT] BETWEEN`, `[NOT] LIKE`, CASE (обе формы), трёхзначная логика NULL
- Подзапросы: скалярные, EXISTS, в том числе коррелированные; `WITH a AS (...), b AS (...)`; UNION и UNION ALL
- Агрегаты COUNT(*), COUNT(x), COUNT(DISTINCT x), SUM, AVG, MIN, MAX; функции ABS, LENGTH, UPPER, LOWER, ROUND, COALESCE, SUBSTR, IFNULL
- Ошибка в запросе: исключение `minisql.SQLError`
