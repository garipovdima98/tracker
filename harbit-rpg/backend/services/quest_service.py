# backend/services/quest_service.py
from datetime import datetime, timedelta
from backend.db import write_transaction, read_query
from backend.services.achievement_service import check_achievements

QUESTS = [
    {
        "id": "daily_1",
        "title": "Разминка",
        "desc": "Выполни 1 задачу за сегодня",
        "type": "daily",
        "target": 1,
        "reward_gold": 10,
        "reward_xp": 15,
    },
    {
        "id": "daily_3",
        "title": "Продуктивный день",
        "desc": "Выполни 3 задачи за сегодня",
        "type": "daily",
        "target": 3,
        "reward_gold": 30,
        "reward_xp": 50,
    },
    {
        "id": "weekly_10",
        "title": "Марафонец",
        "desc": "Выполни 10 задач за последние 7 дней",
        "type": "weekly",
        "target": 10,
        "reward_gold": 100,
        "reward_xp": 150,
    },
]


def get_quests_status(user_id: int) -> list:
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = today - timedelta(days=6)

    daily_row = read_query(
        """SELECT COUNT(*) AS cnt FROM [Журнал_выполнения]
           INNER JOIN [Задачи] ON [Журнал_выполнения].Код_задачи = [Задачи].Код_задачи
           WHERE [Задачи].Код_пользователя=? AND [Журнал_выполнения].Статус='completed'
             AND [Журнал_выполнения].Дата_отметки = ?""",
        (user_id, today)
    )
    daily_count = daily_row[0]["cnt"] or 0 if daily_row else 0

    weekly_row = read_query(
        """SELECT COUNT(*) AS cnt FROM [Журнал_выполнения]
           INNER JOIN [Задачи] ON [Журнал_выполнения].Код_задачи = [Задачи].Код_задачи
           WHERE [Задачи].Код_пользователя=? AND [Журнал_выполнения].Статус='completed'
             AND [Журнал_выполнения].Дата_отметки >= ?""",
        (user_id, week_ago)
    )
    weekly_count = weekly_row[0]["cnt"] or 0 if weekly_row else 0

    claimed_rows = read_query(
        "SELECT Код_квеста, Дата_получения FROM [Полученные_квесты] WHERE Код_пользователя=?",
        (user_id,)
    )
    
    claimed_map = {}
    for r in claimed_rows:
        qid = r["Код_квеста"]
        dt = r["Дата_получения"]
        if qid not in claimed_map:
            claimed_map[qid] = []
        claimed_map[qid].append(dt)

    result = []
    for q in QUESTS:
        current = daily_count if q["type"] == "daily" else weekly_count
        
        is_claimed = False
        if q["id"] in claimed_map:
            for dt in claimed_map[q["id"]]:
                if q["type"] == "daily" and dt >= today:
                    is_claimed = True
                elif q["type"] == "weekly" and dt >= week_ago:
                    is_claimed = True
                    
        result.append({
            **q,
            "progress": min(current, q["target"]),
            "completed": current >= q["target"],
            "is_claimed": is_claimed
        })
    return result


def claim_quest(user_id: int, quest_id: str) -> dict:
    q = next((x for x in QUESTS if x["id"] == quest_id), None)
    if not q:
        raise ValueError("Квест не найден")

    def _tx(cur):
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        week_ago = today - timedelta(days=6)

        # 1. Проверяем, не забран ли уже
        if q["type"] == "daily":
            cur.execute(
                "SELECT Код_квеста FROM [Полученные_квесты] WHERE Код_пользователя=? AND Код_квеста=? AND Дата_получения >= ?",
                user_id, quest_id, today
            )
        else:
            cur.execute(
                "SELECT Код_квеста FROM [Полученные_квесты] WHERE Код_пользователя=? AND Код_квеста=? AND Дата_получения >= ?",
                user_id, quest_id, week_ago
            )
        if cur.fetchone():
            raise ValueError("Награда за этот квест уже получена")

        # 2. Проверяем, выполнены ли условия
        if q["type"] == "daily":
            cur.execute(
                """SELECT COUNT(*) AS cnt FROM [Журнал_выполнения]
                   INNER JOIN [Задачи] ON [Журнал_выполнения].Код_задачи = [Задачи].Код_задачи
                   WHERE [Задачи].Код_пользователя=? AND [Журнал_выполнения].Статус='completed'
                     AND [Журнал_выполнения].Дата_отметки = ?""",
                user_id, today
            )
        else:
            cur.execute(
                """SELECT COUNT(*) AS cnt FROM [Журнал_выполнения]
                   INNER JOIN [Задачи] ON [Журнал_выполнения].Код_задачи = [Задачи].Код_задачи
                   WHERE [Задачи].Код_пользователя=? AND [Журнал_выполнения].Статус='completed'
                     AND [Журнал_выполнения].Дата_отметки >= ?""",
                user_id, week_ago
            )
        
        row = cur.fetchone()
        current = row.cnt if row else 0
        
        if current < q["target"]:
            raise ValueError("Условия квеста ещё не выполнены")

        # 3. Удаляем старую запись (если есть), чтобы не было конфликта ключей
        cur.execute(
            "DELETE FROM [Полученные_квесты] WHERE Код_пользователя=? AND Код_квеста=?",
            user_id, quest_id
        )

        # 4. Записываем в историю
        cur.execute(
            "INSERT INTO [Полученные_квесты] (Код_пользователя, Код_квеста, Дата_получения) VALUES (?,?,?)",
            user_id, quest_id, datetime.now()
        )

        # 5. Начисляем награду
        cur.execute(
            "UPDATE [Персонажи] SET Золото = Золото + ?, Текущий_опыт = Текущий_опыт + ? WHERE Код_пользователя=?",
            q["reward_gold"], q["reward_xp"], user_id
        )
        
        # 6. Проверяем достижения
        check_achievements(cur, user_id)

        return {"ok": True, "quest": q["title"]}

    return write_transaction(_tx)