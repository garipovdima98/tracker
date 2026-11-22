# backend/routers/inventory.py
from fastapi import APIRouter, Depends, HTTPException

from backend.db import read_query
from backend.routers.auth import current_user_id
from backend.services.shop_service import equip_item, use_item

router = APIRouter(prefix="/inventory", tags=["inventory"])


@router.get("")
def list_inventory(uid: int = Depends(current_user_id)):
    return read_query(
        """SELECT Инвентарь.Код_записи       AS id,
                  Инвентарь.Код_предмета     AS item_id,
                  Предметы.Название          AS title,
                  Предметы.Тип_предмета      AS item_type,
                  Предметы.Бонус_опыта       AS xp_bonus,
                  Предметы.Лечение_здоровья  AS hp_heal,
                  Инвентарь.Надето           AS equipped,
                  Инвентарь.Количество       AS quantity
           FROM [Инвентарь]
           INNER JOIN [Предметы] ON [Инвентарь].Код_предмета = [Предметы].Код_предмета
           WHERE Инвентарь.Код_пользователя=?
           ORDER BY Инвентарь.Код_записи""",
        (uid,),
    )


@router.post("/{inv_id}/equip")
def equip(inv_id: int, uid: int = Depends(current_user_id)):
    try:
        return equip_item(uid, inv_id, True)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{inv_id}/unequip")
def unequip(inv_id: int, uid: int = Depends(current_user_id)):
    try:
        return equip_item(uid, inv_id, False)
    except ValueError as e:
        raise HTTPException(400, str(e))


@router.post("/{inv_id}/use")
def use(inv_id: int, uid: int = Depends(current_user_id)):
    try:
        return use_item(uid, inv_id)
    except ValueError as e:
        raise HTTPException(400, str(e))