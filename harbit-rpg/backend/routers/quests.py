# backend/routers/quests.py
from fastapi import APIRouter, Depends, HTTPException
from backend.routers.auth import current_user_id
from backend.services.quest_service import get_quests_status, claim_quest

router = APIRouter(prefix="/quests", tags=["quests"])

@router.get("")
def list_quests(uid: int = Depends(current_user_id)):
    return get_quests_status(uid)

@router.post("/{quest_id}/claim")
def claim(quest_id: str, uid: int = Depends(current_user_id)):
    try:
        return claim_quest(uid, quest_id)
    except ValueError as e:
        raise HTTPException(400, str(e))