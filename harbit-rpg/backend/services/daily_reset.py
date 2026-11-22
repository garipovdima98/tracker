# backend/services/daily_reset.py
from datetime import datetime, timedelta

from backend.db import write_transaction
from backend.services.achievement_service import check_achievements


def run_daily_reset(user_id: int = None) -> dict:
    """
    Обрабатывает пропущенные daily-задачи за ВЧЕРА.
    Если user_id передан — только для этого пользователя (ручной сброс с дашборда).
    Если None — для всех (cron).
    """

    def _tx(cur):
        yesterday = (datetime.now() - timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        # строка "YYYY-MM-DD 00:00:00" для сравнения с Access DATETIME
        yesterday_str = yesterday.isoformat(sep=" ")

        # 1. Все активные daily-задачи (для нужного пользователя или всех)
        sql = (
            "SELECT Код_задачи, Код_пользователя, Название, "
            "Штраф_здоровье, Серия_дней "
            "FROM [Задачи] "
            "WHERE Тип_задачи='daily' AND Активна=True"
        )
        params = ()
        if user_id is not None:
            sql += " AND Код_пользователя=?"
            params = (user_id,)
        cur.execute(sql, params)
        tasks = cur.fetchall()

        processed = 0
        deaths = 0
        new_achievements = []

        for t in tasks:
            # 2. Уже есть запись за вчера?
            cur.execute(
                "SELECT Статус FROM [Журнал_выполнения] "
                "WHERE Код_задачи=? AND Дата_отметки=?",
                t.Код_задачи, yesterday,
            )
            log = cur.fetchone()

            if log:
                # Если выполнено — streak уже начислен, ничего не делаем
                continue

            # 3. Пропуск: штраф персонажу + сброс streak + запись в журнал
            cur.execute(
                "UPDATE [Задачи] SET Серия_дней=0 WHERE Код_задачи=?",
                t.Код_задачи,
            )
            cur.execute(
                """INSERT INTO [Журнал_выполнения]
                   (Код_задачи, Статус, Дата_отметки)
                   VALUES (?,?,?)""",
                t.Код_задачи, "missed", yesterday,
            )
            processed += 1

            # 4. Штраф HP
            cur.execute(
                "SELECT Код_персонажа, Текущее_здоровье, Макс_здоровье, "
                "Уровень, Золото "
                "FROM [Персонажи] WHERE Код_пользователя=?",
                t.Код_пользователя,
            )
            ch = cur.fetchone()
            if not ch:
                continue

            new_hp = ch.Текущее_здоровье - (t.Штраф_здоровье or 0)

            if new_hp <= 0:
                # «Смерть»: минус уровень, сброс XP, −10% золота, полное HP
                new_level = max(1, ch.Уровень - 1)
                new_gold = int(ch.Золото * 0.9)
                cur.execute(
                    """UPDATE [Персонажи]
                       SET Уровень=?, Текущий_опыт=0, Текущее_здоровье=Макс_здоровье,
                           Золото=?
                       WHERE Код_персонажа=?""",
                    new_level, new_gold, ch.Код_персонажа,
                )
                deaths += 1
            else:
                cur.execute(
                    "UPDATE [Персонажи] SET Текущее_здоровье=? WHERE Код_персонажа=?",
                    new_hp, ch.Код_персонажа,
                )

        # 5. Достижения пересчитываем только если что-то менялось
        if processed or deaths:
            if user_id is not None:
                new_achievements = check_achievements(cur, user_id)
            else:
                # для cron — по всем затронутым пользователям
                cur.execute(
                    "SELECT DISTINCT Код_пользователя FROM [Задачи] "
                    "WHERE Тип_задачи='daily' AND Активна=True"
                )
                for row in cur.fetchall():
                    check_achievements(cur, row.Код_пользователя)

        return {
            "ok": True,
            "processed": processed,
            "deaths": deaths,
            "new_achievements": new_achievements,
        }

    return write_transaction(_tx)