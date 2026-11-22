# backend/services/task_service.py
from datetime import datetime, timedelta

from backend.db import write_transaction
from backend.services.achievement_service import check_achievements


def _today_midnight() -> datetime:
    return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)


def _yesterday_midnight() -> datetime:
    return _today_midnight() - timedelta(days=1)


def xp_for_level(level: int) -> int:
    return 100 + 50 * (level - 1) * level


def _class_bonus(hero_class: str) -> dict:
    """
    Возвращает бонусы класса в процентах.
    """
    c = (hero_class or "").strip().lower()
    if c in ("mage", "маг"):
        return {"xp": 20, "gold": 0, "hp": 0}
    if c in ("rogue", "разбойник"):
        return {"xp": 0, "gold": 20, "hp": 0}
    # воин по умолчанию
    return {"xp": 0, "gold": 0, "hp": 20}


def complete_task(user_id: int, task_id: int) -> dict:
    def _tx(cur):
        today = _today_midnight()
        yesterday = _yesterday_midnight()

        cur.execute(
            """SELECT Код_задачи, Код_пользователя, Название,
                      Награда_опыт, Награда_золото, Серия_дней, Активна
               FROM [Задачи]
               WHERE Код_задачи=? AND Код_пользователя=?""",
            task_id, user_id,
        )
        t = cur.fetchone()
        if not t:
            raise ValueError("Задача не найдена")
        if not t.Активна:
            raise ValueError("Задача неактивна")

        cur.execute(
            "SELECT Код_записи FROM [Журнал_выполнения] "
            "WHERE Код_задачи=? AND Дата_отметки=?",
            task_id, today,
        )
        if cur.fetchone():
            raise ValueError("Задача уже выполнена сегодня")

        cur.execute(
            "SELECT Статус FROM [Журнал_выполнения] "
            "WHERE Код_задачи=? AND Дата_отметки=?",
            task_id, yesterday,
        )
        y = cur.fetchone()
        new_streak = (t.Серия_дней + 1) if (y and y.Статус == "completed") else 1

        # ── Персонаж (нужен класс для бонусов) ──
        cur.execute(
            "SELECT Код_персонажа, Имя_героя, Класс_героя, Уровень, "
            "Текущий_опыт, Опыт_до_уровня, Текущее_здоровье, Макс_здоровье, Золото "
            "FROM [Персонажи] WHERE Код_пользователя=?",
            user_id,
        )
        ch = cur.fetchone()
        if not ch:
            raise ValueError("Персонаж не найден")

        class_bonus = _class_bonus(ch.Класс_героя)

        # ── Бонус экипировки ──
        cur.execute(
            """SELECT SUM(Предметы.Бонус_опыта) AS bonus
               FROM [Инвентарь]
               INNER JOIN [Предметы] ON [Инвентарь].Код_предмета = [Предметы].Код_предмета
               WHERE [Инвентарь].Код_пользователя=? AND [Инвентарь].Надето=True""",
            user_id,
        )
        bonus_row = cur.fetchone()
        equip_bonus = (bonus_row.bonus or 0) if bonus_row else 0

        # ── Итоговые награды ──
        total_xp_pct = 1 + (equip_bonus + class_bonus["xp"]) / 100
        total_gold_pct = 1 + class_bonus["gold"] / 100

        gained_xp = round(t.Награда_опыт * total_xp_pct)
        gained_gold = round((t.Награда_золото or 0) * total_gold_pct)

        # ── Уровни ──
        level = ch.Уровень
        xp = ch.Текущий_опыт + gained_xp
        to_next = ch.Опыт_до_уровня
        leveled_up = False

        while xp >= to_next:
            xp -= to_next
            level += 1
            to_next = xp_for_level(level)
            leveled_up = True

        if leveled_up:
            cur.execute(
                """UPDATE [Персонажи]
                   SET Уровень=?, Текущий_опыт=?, Опыт_до_уровня=?,
                       Макс_здоровье = Макс_здоровье + 10,
                       Текущее_здоровье = Макс_здоровье + 10,
                       Золото = Золото + ?
                   WHERE Код_персонажа=?""",
                level, xp, to_next, gained_gold, ch.Код_персонажа,
            )
        else:
            cur.execute(
                """UPDATE [Персонажи]
                   SET Текущий_опыт=?, Золото = Золото + ?
                   WHERE Код_персонажа=?""",
                xp, gained_gold, ch.Код_персонажа,
            )

        cur.execute(
            """INSERT INTO [Журнал_выполнения]
               (Код_задачи, Статус, Дата_отметки)
               VALUES (?,?,?)""",
            task_id, "completed", today,
        )
        cur.execute(
            "UPDATE [Задачи] SET Серия_дней=? WHERE Код_задачи=?",
            new_streak, task_id,
        )

        new_achievements = check_achievements(cur, user_id)

        return {
            "task_id": task_id,
            "task_title": t.Название,
            "xp_gained": gained_xp,
            "gold_gained": gained_gold,
            "streak": new_streak,
            "level": level,
            "current_xp": xp,
            "xp_to_next": to_next,
            "leveled_up": leveled_up,
            "equip_bonus_pct": equip_bonus,
            "class_bonus": class_bonus,
            "achievements": new_achievements,
        }

    return write_transaction(_tx)