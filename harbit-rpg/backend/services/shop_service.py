# backend/services/shop_service.py
from backend.db import write_transaction
from backend.services.achievement_service import check_achievements


def _norm_type(t: str) -> str:
    """Приводит Тип_предмета к 'potion' / 'equipment'."""
    if not t:
        return ""
    s = str(t).strip().lower()
    if s in ("equipment", "экипировка", "оружие", "доспех", "доспехи", "equip"):
        return "equipment"
    if s in ("potion", "зелье", "эликсир"):
        return "potion"
    return s


def buy_item(user_id: int, item_id: int) -> dict:
    def _tx(cur):
        cur.execute(
            "SELECT Код_предмета, Название, Тип_предмета, Цена, "
            "Бонус_опыта, Лечение_здоровья "
            "FROM [Предметы] WHERE Код_предмета=?",
            item_id,
        )
        item = cur.fetchone()
        if not item:
            raise ValueError("Предмет не найден")

        cur.execute(
            "SELECT Код_персонажа, Золото, Текущее_здоровье, Макс_здоровье "
            "FROM [Персонажи] WHERE Код_пользователя=?",
            user_id,
        )
        ch = cur.fetchone()
        if not ch:
            raise ValueError("Персонаж не найден")

        if ch.Золото < item.Цена:
            raise ValueError(f"Недостаточно золота: нужно {item.Цена}, есть {ch.Золото}")

        # Списываем золото
        cur.execute(
            "UPDATE [Персонажи] SET Золото = Золото - ? WHERE Код_персонажа=?",
            item.Цена, ch.Код_персонажа,
        )

        # UPSERT в инвентарь
        cur.execute(
            "SELECT Код_записи, Количество FROM [Инвентарь] "
            "WHERE Код_пользователя=? AND Код_предмета=?",
            user_id, item_id,
        )
        inv = cur.fetchone()
        if inv:
            cur.execute(
                "UPDATE [Инвентарь] SET Количество = Количество + 1 WHERE Код_записи=?",
                inv.Код_записи,
            )
        else:
            cur.execute(
                """INSERT INTO [Инвентарь]
                   (Код_пользователя, Код_предмета, Надето, Количество)
                   VALUES (?,?,?,?)""",
                user_id, item_id, False, 1,
            )

        # Зелье применяется сразу, если HP не полное
        healed = 0
        if _norm_type(item.Тип_предмета) == "potion" and item.Лечение_здоровья > 0:
            if ch.Текущее_здоровье < ch.Макс_здоровье:
                new_hp = min(ch.Макс_здоровье, ch.Текущее_здоровье + item.Лечение_здоровья)
                healed = new_hp - ch.Текущее_здоровье
                cur.execute(
                    "UPDATE [Персонажи] SET Текущее_здоровье=? WHERE Код_персонажа=?",
                    new_hp, ch.Код_персонажа,
                )

        # Проверка достижений (Шопоголик, Полное здоровье, Богач)
        check_achievements(cur, user_id)

        return {
            "ok": True,
            "item": item.Название,
            "price_paid": item.Цена,
            "gold_left": ch.Золото - item.Цена,
            "healed": healed,
        }

    return write_transaction(_tx)


def equip_item(user_id: int, inv_id: int, equip: bool) -> dict:
    def _tx(cur):
        cur.execute(
            """SELECT Инвентарь.Код_записи, Инвентарь.Код_предмета,
                      Инвентарь.Надето, Предметы.Тип_предмета, Предметы.Название
               FROM [Инвентарь]
               INNER JOIN [Предметы] ON [Инвентарь].Код_предмета = [Предметы].Код_предмета
               WHERE Инвентарь.Код_записи=? AND Инвентарь.Код_пользователя=?""",
            inv_id, user_id,
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Запись инвентаря не найдена")
        if _norm_type(row.Тип_предмета) != "equipment":
            raise ValueError("Надеть можно только экипировку")

        if equip:
            cur.execute(
                """UPDATE [Инвентарь]
                   SET Надето = False
                   WHERE Код_пользователя = ?
                     AND Надето = True
                     AND Код_записи <> ?
                     AND Код_предмета IN (
                         SELECT Код_предмета FROM [Предметы] WHERE Тип_предмета = ?
                     )""",
                user_id, inv_id, row.Тип_предмета,
            )

        cur.execute(
            "UPDATE [Инвентарь] SET Надето=? WHERE Код_записи=?",
            equip, inv_id,
        )
        return {"ok": True, "item": row.Название, "equipped": equip}

    return write_transaction(_tx)


def use_item(user_id: int, inv_id: int) -> dict:
    def _tx(cur):
        cur.execute(
            """SELECT Инвентарь.Код_записи, Инвентарь.Количество,
                      Предметы.Тип_предмета, Предметы.Лечение_здоровья, Предметы.Название
               FROM [Инвентарь]
               INNER JOIN [Предметы] ON [Инвентарь].Код_предмета = [Предметы].Код_предмета
               WHERE Инвентарь.Код_записи=? AND Инвентарь.Код_пользователя=?""",
            inv_id, user_id,
        )
        row = cur.fetchone()
        if not row:
            raise ValueError("Запись инвентаря не найдена")
        if _norm_type(row.Тип_предмета) != "potion":
            raise ValueError("Использовать можно только зелья")
        if row.Количество <= 0:
            raise ValueError("Зелья закончились")

        cur.execute(
            "SELECT Код_персонажа, Текущее_здоровье, Макс_здоровье "
            "FROM [Персонажи] WHERE Код_пользователя=?",
            user_id,
        )
        ch = cur.fetchone()

        if ch.Текущее_здоровье >= ch.Макс_здоровье:
            raise ValueError("Здоровье уже полное, зелье не нужно")

        new_hp = min(ch.Макс_здоровье, ch.Текущее_здоровье + row.Лечение_здоровья)
        healed = new_hp - ch.Текущее_здоровье

        cur.execute(
            "UPDATE [Персонажи] SET Текущее_здоровье=? WHERE Код_персонажа=?",
            new_hp, ch.Код_персонажа,
        )

        if row.Количество == 1:
            cur.execute("DELETE FROM [Инвентарь] WHERE Код_записи=?", inv_id)
        else:
            cur.execute(
                "UPDATE [Инвентарь] SET Количество = Количество - 1 WHERE Код_записи=?",
                inv_id,
            )

        # Проверка достижений (Полное здоровье)
        check_achievements(cur, user_id)

        return {
            "ok": True,
            "item": row.Название,
            "healed": healed,
            "hp": new_hp,
            "max_hp": ch.Макс_здоровье,
        }

    return write_transaction(_tx)