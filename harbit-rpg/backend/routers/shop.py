# backend/routers/shop.py
from fastapi import APIRouter, Depends, HTTPException

from backend.db import read_query
from backend.routers.auth import current_user_id
from backend.services.shop_service import buy_item, equip_item, use_item

router = APIRouter(prefix="/shop", tags=["shop"])


@router.get("/items")
def list_items(uid: int = Depends(current_user_id)):
    """Витрина: все предметы из таблицы Предметы."""
    return read_query(
        """SELECT Код_предмета       AS id,
                  Название           AS title,
                  Тип_предмета       AS item_type,
                  Цена               AS price,
                  Бонус_опыта        AS xp_bonus,
                  Лечение_здоровья   AS hp_heal
           FROM [Предметы]
           ORDER BY Цена"""
    )


@router.post("/buy/{item_id}")
def buy(item_id: int, uid: int = Depends(current_user_id)):
    try:
        return buy_item(uid, item_id)
    except ValueError as e:
        raise HTTPException(400, str(e))