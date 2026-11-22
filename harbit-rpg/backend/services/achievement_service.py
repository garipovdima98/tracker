# backend/services/achievement_service.py
from datetime import datetime


def _norm_type(t: str) -> str:
    """Приводит Тип_условия к латинице в нижнем регистре."""
    if not t:
        return ""
    s = str(t).strip().lower().replace(" ", "").replace("_", "")
    mapping = {
        "сериядней": "streak",
        "серия": "streak",
        "streak": "streak",
        "уровень": "level",
        "level": "level",
        "золото": "gold",
        "gold": "gold",
        "задач": "tasks_completed",
        "задачи": "tasks_completed",
        "выполнено": "tasks_completed",
        "taskscompleted": "tasks_completed",
        "полноеhp": "hp_full",
        "hpfull": "hp_full",
        "itemsbought": "items_bought",
        "куплено": "items_bought",
        "taskscreated": "tasks_created",
        "создано": "tasks_created",
        "daysregistered": "days_registered",
    }
    return mapping.get(s, s)


def _get_user_stats(cur, user_id: int) -> dict:
    """Собирает все метрики пользователя для проверки достижений."""

    # Персонаж: уровень, золото, HP
    cur.execute(
        "SELECT Уровень, Золото, Текущее_здоровье, Макс_здоровье "
        "FROM [Персонажи] WHERE Код_пользователя=?",
        user_id,
    )
    ch = cur.fetchone()
    level = ch.Уровень if ch else 0
    gold = ch.Золото if ch else 0
    hp_full = 1 if (ch and ch.Текущее_здоровье >= ch.Макс_здоровье) else 0

    # Streak: максимальная серия среди задач
    cur.execute(
        "SELECT MAX(Серия_дней) AS max_streak FROM [Задачи] WHERE Код_пользователя=?",
        user_id,
    )
    row = cur.fetchone()
    max_streak = (row.max_streak or 0) if row else 0

    # Выполненные задачи
    cur.execute(
        """SELECT COUNT(*) AS cnt
           FROM [Журнал_выполнения]
           INNER JOIN [Задачи] ON [Журнал_выполнения].Код_задачи = [Задачи].Код_задачи
           WHERE [Задачи].Код_пользователя=? AND [Журнал_выполнения].Статус='completed'""",
        user_id,
    )
    row = cur.fetchone()
    tasks_completed = row.cnt if row else 0

    # Куплено предметов (сумма quantity)
    cur.execute(
        "SELECT SUM(Количество) AS cnt FROM [Инвентарь] WHERE Код_пользователя=?",
        user_id,
    )
    row = cur.fetchone()
    items_bought = (row.cnt or 0) if row else 0

    # Создано задач
    cur.execute(
        "SELECT COUNT(*) AS cnt FROM [Задачи] WHERE Код_пользователя=?",
        user_id,
    )
    row = cur.fetchone()
    tasks_created = row.cnt if row else 0

    # Дней с регистрации
    cur.execute(
        "SELECT Дата_регистрации FROM [Пользователи] WHERE Код_пользователя=?",
        user_id,
    )
    row = cur.fetchone()
    if row and row.Дата_регистрации:
        delta = datetime.now() - row.Дата_регистрации
        days_registered = max(0, delta.days)
    else:
        days_registered = 0

    return {
        "level": level,
        "gold": gold,
        "streak": max_streak,
        "tasks_completed": tasks_completed,
        "hp_full": hp_full,
        "items_bought": items_bought,
        "tasks_created": tasks_created,
        "days_registered": days_registered,
    }


def check_achievements(cur, user_id: int) -> list[dict]:
    """
    Проверяет ещё не полученные достижения и выдаёт подходящие.
    Вызывать ВНУТРИ уже открытой транзакции (cur снаружи).
    Возвращает список новых: [{"id", "title", "description"}, ...].
    """
    stats = _get_user_stats(cur, user_id)

    cur.execute(
        """SELECT Достижения.Код_достижения   AS id,
                  Достижения.Название         AS title,
                  Достижения.Описание         AS description,
                  Достижения.Тип_условия      AS condition_type,
                  Достижения.Значение_условия AS condition_value
           FROM [Достижения]
           WHERE Достижения.Код_достижения NOT IN (
               SELECT Код_достижения FROM [Достижения_пользователей]
               WHERE Код_пользователя = ?
           )""",
        user_id,
    )
    candidates = cur.fetchall()

    unlocked = []
    now = datetime.now()

    for a in candidates:
        cond = _norm_type(a.condition_type)
        have = stats.get(cond, 0)
        need = a.condition_value or 0

        if have >= need:
            cur.execute(
                """INSERT INTO [Достижения_пользователей]
                   (Код_пользователя, Код_достижения, Дата_получения)
                   VALUES (?,?,?)""",
                user_id, a.id, now,
            )
            unlocked.append({
                "id": a.id,
                "title": a.title,
                "description": a.description,
            })

    return unlocked