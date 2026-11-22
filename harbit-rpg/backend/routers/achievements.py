# backend/routers/achievements.py
from fastapi import APIRouter, Depends

from backend.db import read_query
from backend.routers.auth import current_user_id

router = APIRouter(prefix="/achievements", tags=["achievements"])


@router.get("")
def list_achievements(uid: int = Depends(current_user_id)):
    all_ach = read_query(
        """SELECT Код_достижения      AS id,
                  Название            AS title,
                  Описание            AS description,
                  Тип_условия         AS condition_type,
                  Значение_условия    AS condition_value
           FROM [Достижения]
           ORDER BY Код_достижения"""
    )
    got = read_query(
        """SELECT Код_достижения AS id, Дата_получения AS unlocked_at
           FROM [Достижения_пользователей]
           WHERE Код_пользователя=?""",
        (uid,),
    )
    got_map = {g["id"]: g["unlocked_at"] for g in got}

    for a in all_ach:
        a["unlocked"] = a["id"] in got_map
        a["unlocked_at"] = got_map.get(a["id"])
    return all_ach