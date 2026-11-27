# backend/inspect_db.py
import os
import sys
import pyodbc

# Разрешаем импорт соседних модулей (db.py)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import CONN_STR, DB_PATH


def main():
    print(f"DB: {DB_PATH}\n")
    with pyodbc.connect(CONN_STR, autocommit=True) as conn:
        cur = conn.cursor()
        tables = sorted(
            r.table_name for r in cur.tables(tableType="TABLE").fetchall()
            if not r.table_name.startswith("MSys")
        )
        print(f"Найдено таблиц: {len(tables)}\n")

        for t in tables:
            print(f"═══ [{t}] ═══")
            try:
                cur.execute(f"SELECT * FROM [{t}] WHERE 1=0")
            except Exception as e:
                print(f"   !!! не удалось прочитать: {e}\n")
                continue

            for c in cur.description:
                name, type_code, _, size, _, _, null_ok = c
                null = "NULL" if null_ok else "NOT NULL"
                type_name = getattr(type_code, "__name__", str(type_code))
                size_str = size if size is not None else "-"
                print(f"   {name:<24} type={type_name:<12} size={size_str:<6} {null}")

            try:
                cur.execute(f"SELECT COUNT(*) FROM [{t}]")
                print(f"   ── строк: {cur.fetchone()[0]}")
            except Exception as e:
                print(f"   ── count error: {e}")
            print()


if __name__ == "__main__":
    main()