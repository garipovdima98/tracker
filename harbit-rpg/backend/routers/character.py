# backend/routers/character.py
from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException

from backend.db import read_one, read_query
from backend.routers.auth import current_user_id

router = APIRouter(prefix="/character", tags=["character"])


@router.get("/me")
def my_character(uid: int = Depends(current_user_id)):
    ch = read_one(
        """SELECT Код_персонажа          AS id,
                  Код_пользователя      AS user_id,
                  Имя_героя             AS hero_name,
                  Класс_героя           AS hero_class,
                  Уровень               AS hero_level,
                  Текущий_опыт          AS current_xp,
                  Опыт_до_уровня        AS xp_to_next_level,
                  Текущее_здоровье      AS current_hp,
                  Макс_здоровье         AS max_hp,
                  Золото                AS gold
           FROM [Персонажи] WHERE Код_пользователя=?""",
        (uid,),
    )
    if not ch:
        raise HTTPException(404, "Персонаж не найден")
    return ch


@router.get("/stats")
def character_stats(uid: int = Depends(current_user_id)):
    """
    Аналитика для страницы «Герой»:
      - счётчики (выполнено/пропущено/серия)
      - график активности за 14 дней
    """
    # Счётчики
    row = read_one(
        """SELECT
              SUM(IIF([Журнал_выполнения].Статус='completed', 1, 0)) AS total_completed,
              SUM(IIF([Журнал_выполнения].Статус='missed',    1, 0)) AS total_missed
           FROM [Журнал_выполнения]
           INNER JOIN [Задачи] ON [Журнал_выполнения].Код_задачи = [Задачи].Код_задачи
           WHERE [Задачи].Код_пользователя=?""",
        (uid,),
    )
    total_completed = (row["total_completed"] if row else 0) or 0
    total_missed = (row["total_missed"] if row else 0) or 0

    streak_row = read_one(
        "SELECT MAX(Серия_дней) AS max_streak FROM [Задачи] WHERE Код_пользователя=?",
        (uid,),
    )
    max_streak = (streak_row["max_streak"] if streak_row else 0) or 0

    # График за 14 дней
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    days = []
    for i in range(13, -1, -1):
        day = today - timedelta(days=i)
        row = read_one(
            """SELECT COUNT(*) AS cnt
               FROM [Журнал_выполнения]
               INNER JOIN [Задачи] ON [Журнал_выполнения].Код_задачи = [Задачи].Код_задачи
               WHERE [Задачи].Код_пользователя=?
                 AND [Журнал_выполнения].Статус='completed'
                 AND [Журнал_выполнения].Дата_отметки=?""",
            (uid, day),
        )
        cnt = (row["cnt"] if row else 0) or 0
        days.append({
            "date": day.strftime("%Y-%m-%d"),
            "label": day.strftime("%d.%m"),
            "count": cnt,
        })

    return {
        "total_completed": total_completed,
        "total_missed": total_missed,
        "max_streak": max_streak,
        "days": days,
    }