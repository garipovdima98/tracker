# backend/routers/cron.py
from fastapi import APIRouter, Depends, HTTPException, Header

from backend.routers.auth import current_user_id
from backend.services.daily_reset import run_daily_reset

router = APIRouter(prefix="/cron", tags=["cron"])

CRON_SECRET = "dev-cron-secret-change-me"  # смени на свой, если надо


@router.post("/daily-reset")
def daily_reset_manual(
    x_cron_secret: str | None = Header(default=None, alias="X-Cron-Secret"),
    uid: int = Depends(current_user_id),
):
    """
    Ручной запуск сброса:
      - из cron-джобы передаётся X-Cron-Secret (защита),
      - либо обычный пользователь через дашборд — только для себя.
    """
    if x_cron_secret:
        # защищённый cron-запуск для всех пользователей
        if x_cron_secret != CRON_SECRET:
            raise HTTPException(401, "Неверный cron-секрет")
        return run_daily_reset(user_id=None)

    # обычный пользователь — только для себя
    return run_daily_reset(user_id=uid)