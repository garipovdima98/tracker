# backend/main.py
import os
import sys
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from backend.routers import auth, character, tasks, shop, inventory, achievements, cron, quests
from backend.services.daily_reset import run_daily_reset

app = FastAPI(title="Habit RPG")

app.include_router(auth.router, prefix="/api")
app.include_router(character.router, prefix="/api")
app.include_router(tasks.router, prefix="/api")
app.include_router(shop.router, prefix="/api")
app.include_router(inventory.router, prefix="/api")
app.include_router(achievements.router, prefix="/api")
app.include_router(cron.router, prefix="/api")
app.include_router(quests.router, prefix="/api")

FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

if os.path.exists(FRONTEND_DIR):
    print(f"✅ Папка frontend найдена: {FRONTEND_DIR}")
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="static")
else:
    print(f"❌ ОШИБКА: Папка frontend НЕ найдена по пути: {FRONTEND_DIR}")

# ⭐ Ежедневный сброс в 00:05
scheduler = BackgroundScheduler(timezone="Europe/Moscow")


@scheduler.scheduled_job(CronTrigger(hour=0, minute=5))
def _daily_reset_job():
    try:
        result = run_daily_reset(user_id=None)
        print(f"[DAILY RESET] {result}")
    except Exception as e:
        print(f"[DAILY RESET ERROR] {e}")


@app.on_event("startup")
def _startup():
    scheduler.start()
    print("[APScheduler] запущен, ежедневный сброс в 00:05")


@app.on_event("shutdown")
def _shutdown():
    scheduler.shutdown()