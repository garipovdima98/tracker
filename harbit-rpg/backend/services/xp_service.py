# backend/services/xp_service.py
def xp_for_level(level: int) -> int:
    """Порог следующего уровня: 100, 250, 450, 700, 1000, ..."""
    return 100 + 50 * (level - 1) * level


def apply_xp(cur, character_row, gained_xp: int):
    """
    character_row — строка с полями:
      Код_персонажа, Уровень, Текущий_опыт, Опыт_до_уровня, Макс_здоровье
    Возвращает (new_level, leveled_up).
    """
    level = character_row.Уровень
    xp = character_row.Текущий_опыт + gained_xp
    to_next = character_row.Опыт_до_уровня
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
                   Текущее_здоровье = Макс_здоровье + 10
               WHERE Код_персонажа=?""",
            level, xp, to_next, character_row.Код_персонажа,
        )
    else:
        cur.execute(
            "UPDATE [Персонажи] SET Текущий_опыт=? WHERE Код_персонажа=?",
            xp, character_row.Код_персонажа,
        )

    return level, leveled_up