# backend/db.py
import os
import threading
import pyodbc

# ⚠️ Путь к твоей БД
DB_PATH = r"G:\harbit-rpg\data\habit_rpg.accdb"

CONN_STR = (
    r"DRIVER={Microsoft Access Driver (*.mdb, *.accdb)};"
    f"DBQ={DB_PATH};"
)

_write_lock = threading.Lock()


def get_conn(autocommit: bool = False) -> pyodbc.Connection:
    if not os.path.exists(DB_PATH):
        raise FileNotFoundError(
            f"Файл БД не найден: {DB_PATH}\n"
            f"Проверь имя файла в G:\\harbit-rpg\\data\\"
        )
    return pyodbc.connect(CONN_STR, autocommit=autocommit)


def read_query(sql: str, params: tuple = ()) -> list[dict]:
    with get_conn(autocommit=True) as conn:
        cur = conn.cursor()
        cur.execute(sql, params)
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, row)) for row in cur.fetchall()]


def read_one(sql: str, params: tuple = ()) -> dict | None:
    rows = read_query(sql, params)
    return rows[0] if rows else None


def write_transaction(fn):
    """fn(cursor) в одной транзакции под глобальным локом."""
    with _write_lock:
        conn = get_conn(autocommit=False)
        try:
            cur = conn.cursor()
            result = fn(cur)
            conn.commit()
            return result
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()


def last_insert_id(cur) -> int:
    cur.execute("SELECT @@IDENTITY")
    return int(cur.fetchone()[0])